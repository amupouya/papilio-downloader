from collections.abc import Awaitable, Callable
from typing import Protocol

from src.apps.telegram.connections.bots.domain.results.accounts import (
    TelegramBotAccess,
)


class ITelegramInbox(Protocol):
    async def receive(
        self,
        bot_id: int,
        secret: str | None,
        read_body: Callable[[], Awaitable[bytes]],
    ) -> None: ...


class ITelegramUpdates(Protocol):
    async def dispatch(
        self, bot_id: int, access: TelegramBotAccess, payload: bytes
    ) -> None: ...
