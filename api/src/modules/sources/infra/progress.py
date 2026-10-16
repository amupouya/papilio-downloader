import threading
import time
from pathlib import Path

from src.modules.sources.domain.progress import CollectionMeter, StreamBudget
from src.modules.sources.domain.urls import safe_title


class ExtractionProgress:
    def __init__(self, root: Path, entries: list[dict], title: str):
        # Fragment callbacks run concurrently; updates also call publish.
        self._lock = threading.RLock()
        self.root = root
        self.current = 0
        self.last_write = 0.0
        self.active = False
        self.encoding: dict[int, float] = {}
        self.title = safe_title(title) or "دانلود شما"
        budgets = tuple(
            tuple(
                StreamBudget(
                    str(part.get("format_id") or "single"),
                    part.get("filesize"),
                )
                for part in entry.get("requested_formats") or [entry]
            )
            for entry in entries
        )
        self.meter = CollectionMeter(budgets)
        self.publish(force=True)

    def hook(self, event: dict):
        with self._lock:
            info = event.get("info_dict") or {}
            self.meter.observe(
                self.current,
                str(info.get("format_id") or "single"),
                int(event.get("downloaded_bytes") or 0),
                event.get("total_bytes"),
            )
            index, count = (
                event.get("fragment_index"),
                event.get("fragment_count"),
            )
            if isinstance(index, int) and isinstance(count, int):
                self.meter.observe_fragments(
                    self.current,
                    str(info.get("format_id") or "single"),
                    index,
                    count,
                )
                self.active = self.active or index > 0
            self.active = self.active or bool(event.get("downloaded_bytes"))
            self.publish()

    def processing(self, index: int, fraction: float):
        with self._lock:
            self.active = True
            self.encoding[index] = min(1.0, max(0.0, fraction))
            self.publish()

    def verified(self, index: int):
        with self._lock:
            self.meter.verify(index)
            self.encoding.pop(index, None)
            self.active = True
            self.publish(force=True)

    def publish(self, *, force=False):
        with self._lock:
            if not force and time.monotonic() - self.last_write < 0.5:
                return
            temporary = self.root / "progress.tmp"
            base = self.meter.snapshot()
            fractions = []
            for index, item in enumerate(self.meter.items):
                if item.verified:
                    fractions.append(1.0)
                elif index in self.encoding:
                    fractions.append(0.9 + 0.09 * self.encoding[index])
                else:
                    fractions.append(0.9 * self.meter.item_fraction(index))
            verified = sum(item.verified for item in self.meter.items)
            percent = (
                min(99, int(100 * sum(fractions) / len(fractions)))
                if self.active
                else None
            )
            if verified == len(fractions):
                percent = 100
            snapshot = base.model_copy(
                update={
                    "title": self.title,
                    "percent": percent,
                    "basis": "items" if len(fractions) > 1 else base.basis,
                    "completed_items": verified,
                }
            )
            temporary.write_text(snapshot.model_dump_json())
            temporary.replace(self.root / "progress.json")
            self.last_write = time.monotonic()
