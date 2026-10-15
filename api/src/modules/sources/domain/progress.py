from dataclasses import dataclass, field
from math import floor

from downloader_contracts.api import TransferProgress


@dataclass(frozen=True)
class StreamBudget:
    id: str
    bytes: int | None


@dataclass
class MediaProgress:
    totals: dict[str, int | None]
    received: dict[str, int] = field(default_factory=dict)
    fragments: dict[str, tuple[int, int]] = field(default_factory=dict)
    verified: bool = False


class CollectionMeter:
    def __init__(self, budgets: tuple[tuple[StreamBudget, ...], ...]):
        if not 1 <= len(budgets) <= 50:
            raise ValueError("collection_unsupported")
        self.items = [
            MediaProgress({p.id: p.bytes for p in item}) for item in budgets
        ]
        self.byte_basis = len(self.items) == 1 or all(
            part.bytes is not None and part.bytes > 0
            for item in budgets
            for part in item
        )

    def observe(
        self, item: int, stream: str, received: int, total: int | None
    ):
        state = self.items[item]
        if stream not in state.totals:
            if len(state.totals) != 1:
                return
            stream = next(iter(state.totals))
        state.received[stream] = max(0, received)
        if total is not None and total > 0:
            state.totals[stream] = total

    def observe_fragments(
        self, item: int, stream: str, completed: int, total: int
    ) -> None:
        state = self.items[item]
        if stream not in state.totals:
            if len(state.totals) != 1:
                return
            stream = next(iter(state.totals))
        if total > 0 and 0 <= completed <= total:
            state.fragments[stream] = (completed, total)

    def verify(self, item: int):
        self.items[item].verified = True

    def item_fraction(self, item: int) -> float:
        return self._fraction(self.items[item])

    def snapshot(self) -> TransferProgress:
        completed = sum(item.verified for item in self.items)
        received = sum(sum(item.received.values()) for item in self.items)
        totals = [size for item in self.items for size in item.totals.values()]
        known = (
            self.byte_basis
            and bool(totals)
            and all(size is not None and size > 0 for size in totals)
        )
        if known:
            total = sum(size for size in totals if size is not None)
            fraction = received / total
            basis = "bytes"
        else:
            fractions = [self._fraction(item) for item in self.items]
            fraction = sum(fractions) / len(self.items)
            basis = (
                "parts"
                if len(self.items) == 1 and self.items[0].fragments
                else "items"
            )
        percent = (
            100
            if completed == len(self.items)
            else min(99, floor(100 * fraction))
        )
        if (
            not known
            and len(self.items) == 1
            and completed == 0
            and fraction == 0
        ):
            percent = None
        return TransferProgress(
            bytes=received,
            percent=percent,
            basis=basis,
            completed_items=completed,
            total_items=len(self.items),
        )

    def _fraction(self, item: MediaProgress) -> float:
        if item.verified:
            return 1
        fractions = [
            min(0.99, item.received.get(stream, 0) / size)
            if size is not None and size > 0
            else min(
                0.99, item.fragments[stream][0] / item.fragments[stream][1]
            )
            if stream in item.fragments
            else 0
            for stream, size in item.totals.items()
        ]
        return sum(fractions) / len(fractions) if fractions else 0
