from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True, slots=True)
class DeliveryEvidence:
    outcome: Literal["sent", "rejected", "unknown"]
    receipt: int | None = None
    cache_miss: bool = False

    @classmethod
    def from_response(cls, outcome: str, receipt: int | None):
        if outcome == "sent" and receipt is not None and receipt > 0:
            return cls("sent", receipt)
        if outcome == "cache_miss":
            return cls("rejected", cache_miss=True)
        if outcome == "rejected":
            return cls("rejected")
        return cls("unknown")
