from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True, slots=True)
class DeliveryRequestKey:
    source: Literal["update", "mini_app"]
    value: int
