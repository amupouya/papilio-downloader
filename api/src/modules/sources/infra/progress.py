import time
from pathlib import Path

from src.modules.sources.domain.progress import CollectionMeter, StreamBudget
from src.modules.sources.domain.urls import safe_filename


class ExtractionProgress:
    def __init__(self, root: Path, entries: list[dict], title: str):
        self.root = root
        self.current = 0
        self.last_write = 0.0
        self.title = safe_filename("https://file.invalid/" + title)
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
        info = event.get("info_dict") or {}
        self.meter.observe(
            self.current,
            str(info.get("format_id") or "single"),
            int(event.get("downloaded_bytes") or 0),
            event.get("total_bytes"),
        )
        index, count = event.get("fragment_index"), event.get("fragment_count")
        if isinstance(index, int) and isinstance(count, int):
            self.meter.observe_fragments(
                self.current,
                str(info.get("format_id") or "single"),
                index,
                count,
            )
        self.publish()

    def verified(self, index: int):
        self.meter.verify(index)
        self.publish(force=True)

    def publish(self, *, force=False):
        if not force and time.monotonic() - self.last_write < 0.5:
            return
        temporary = self.root / "progress.tmp"
        snapshot = self.meter.snapshot().model_copy(
            update={"title": self.title}
        )
        temporary.write_text(snapshot.model_dump_json())
        temporary.replace(self.root / "progress.json")
        self.last_write = time.monotonic()
