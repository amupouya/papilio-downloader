from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True, slots=True)
class DeliveryEvidence:
    outcome: Literal["sent", "rejected", "unknown"]
    receipt: int | None = None

    @classmethod
    def from_response(cls, outcome: str, receipt: int | None):
        if outcome == "sent" and receipt is not None and receipt > 0:
            return cls("sent", receipt)
        if outcome == "rejected":
            return cls("rejected")
        return cls("unknown")
