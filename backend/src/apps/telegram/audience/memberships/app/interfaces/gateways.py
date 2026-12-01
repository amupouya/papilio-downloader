"""Read membership status from Telegram."""

from typing import Protocol

from src.apps.telegram.connections.bots.domain.models.accounts import (
    TelegramBotAccess,
)


class IMembershipGateway(Protocol):
    async def is_member(
        self, access: TelegramBotAccess, chat_id: int, telegram_user_id: int
    ) -> bool | None:
        """Return None if Telegram did not supply a reliable answer."""
        ...
