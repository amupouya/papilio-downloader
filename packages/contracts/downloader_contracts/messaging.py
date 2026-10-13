from dataclasses import dataclass


@dataclass(frozen=True)
class Message:
    id: str
    group: str
    kind: str
    aggregate_id: str
