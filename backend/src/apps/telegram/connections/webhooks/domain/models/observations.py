from dataclasses import dataclass
from datetime import datetime

from src.apps.telegram.connections.webhooks.domain.enums.observation import (
    WebhookObservationFailure,
)


@dataclass(frozen=True, slots=True)
class TelegramWebhookObservation:
    registered: bool
    host: str | None
    pending_updates: int
    allowed_updates: tuple[str, ...] | None
    max_connections: int | None
    last_error_at: datetime | None


type WebhookObservationResult = (
    TelegramWebhookObservation | WebhookObservationFailure
)
