from datetime import datetime
from typing import Protocol

from src.apps.telegram.connections.bots.domain.results.accounts import (
    TelegramBotAccess,
)
from src.apps.telegram_ui.deliveries.domain.requests import (
    TelegramMessageExpiry,
)


class ITelegramExpiryTimer(Protocol):
    async def schedule(
        self, expiry: TelegramMessageExpiry, at: datetime
    ) -> None: ...


class ITelegramMessageRemoval(Protocol):
    async def delete(
        self, expiry: TelegramMessageExpiry, access: TelegramBotAccess
    ) -> int | None: ...
