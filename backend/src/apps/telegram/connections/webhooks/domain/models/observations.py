from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


@dataclass(frozen=True, slots=True)
class TelegramWebhookObservation:
    registered: bool
    host: str | None
    pending_updates: int
    allowed_updates: tuple[str, ...] | None
    max_connections: int | None
    last_error_at: datetime | None


class WebhookObservationFailure(StrEnum):
    UNCONFIRMED = "telegram_webhook_unconfirmed"
    REJECTED = "telegram_webhook_rejected"


type WebhookObservationResult = (
    TelegramWebhookObservation | WebhookObservationFailure
)
