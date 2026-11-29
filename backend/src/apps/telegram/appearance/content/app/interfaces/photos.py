from collections.abc import Awaitable, Callable
from typing import Protocol

from aiogram.types import InputFile


class ITelegramPhoto(Protocol):
    async def send(
        self,
        bot_id: int,
        image: str,
        send: Callable[[str | InputFile], Awaitable[object]],
    ) -> None: ...
