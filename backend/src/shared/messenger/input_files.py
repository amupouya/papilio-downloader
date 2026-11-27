from collections.abc import AsyncGenerator

from aiogram import Bot
from aiogram.types import InputFile
from anyio.abc import ByteReceiveStream


class TelegramFileInput(InputFile):
    def __init__(self, filename: str, source: ByteReceiveStream) -> None:
        super().__init__(filename=filename)
        self.source = source

    async def read(self, bot: Bot) -> AsyncGenerator[bytes]:
        """Feed bounded plaintext chunks to aiogram without buffering."""
        async for chunk in self.source:
            yield chunk
