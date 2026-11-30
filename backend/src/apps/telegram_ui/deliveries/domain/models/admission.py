"""Payloads and data for this capability."""

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True, slots=True)
class DeliveryRequestKey:
    source: Literal["update", "mini_app"]
    value: int


@dataclass(frozen=True, slots=True)
class SharedDeliveryTarget:
    chat_id: int
    message_id: int
    thread_id: int | None = None
    credit_user: bool = True
