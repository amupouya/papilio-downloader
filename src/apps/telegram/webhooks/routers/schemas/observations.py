from datetime import datetime

from papilio.schemas.outputs import BaseOutput


class TelegramWebhookOutput(BaseOutput):
    registered: bool
    host: str | None
    pending_updates: int
    allowed_updates: tuple[str, ...] | None
    max_connections: int | None
    last_error_at: datetime | None
