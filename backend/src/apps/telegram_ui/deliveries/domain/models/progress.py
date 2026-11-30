from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal

from src.apps.telegram.appearance.buttons.domain.models.appearance import (
    TelegramButtonAppearance,
)
from src.apps.telegram.connections.bots.domain.models.accounts import (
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
    show_status_button: bool = True


@dataclass(frozen=True, slots=True)
class PendingDelivery:
    message: DeliveryMessage
    ready: int
    total: int
    running_job: int | None
    kind: Literal["pending"] = "pending"
