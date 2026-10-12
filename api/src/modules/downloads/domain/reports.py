"""Receipt-backed report inputs and exact display percentage allocation."""

from dataclasses import dataclass


@dataclass(frozen=True)
class DeliveredSource:
    url: str
    files: int


def percentages(counts: tuple[int, ...]) -> tuple[int, ...]:
    if any(count < 0 for count in counts):
        raise ValueError("invalid_count")
    total = sum(counts)
    if not total:
        return (0,) * len(counts)
    parts = [count * 1000 // total for count in counts]
    remainder = 1000 - sum(parts)
    order = sorted(
        range(len(counts)),
        key=lambda index: (-(counts[index] * 1000 % total), index),
    )
    for index in order[:remainder]:
        parts[index] += 1
    return tuple(parts)
