from datetime import datetime

from papilio.schemas.outputs import BaseOutput


class TelegramBotAccountOutput(BaseOutput):
    id: int
    telegram_id: int
    name: str
    username: str | None
    inline_queries: bool
    owner_telegram_id: int | None
    owner_premium: bool | None
    connected: bool | None
    checked_at: datetime
