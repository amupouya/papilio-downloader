from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal

from src.apps.telegram.appearance.buttons.domain.results.appearance import (
    TelegramButtonAppearance,
)
from src.apps.telegram.connections.bots.domain.results.accounts import (
    TelegramBotAccess,
)


@dataclass(frozen=True, slots=True)
class DeliveryMessage:
    delivery_id: int
    chat_id: int
    message_id: int
    access: TelegramBotAccess
    texts: Mapping[str, str]
    status_button: TelegramButtonAppearance | None = None


@dataclass(frozen=True, slots=True)
class PendingDelivery:
    message: DeliveryMessage
    ready: int
    total: int
    running_job: int | None
    kind: Literal["pending"] = "pending"
