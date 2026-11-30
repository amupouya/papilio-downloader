from collections.abc import Awaitable, Callable
from typing import Protocol

from aiogram.exceptions import ClientDecodeError, TelegramAPIError
from aiogram.types import InputFile
from papilio.errors.exceptions import NotFoundException

from src.apps.core.storage.files.app.interfaces.downloads import IFileDownload
from src.apps.telegram.appearance.content.domain.dtos.images import (
    TelegramImageReference,
)
from src.shared.messenger.input_files import TelegramFileInput


class ITelegramPhoto(Protocol):
    async def send(
        self,
        bot_id: int,
        image: str,
        send: Callable[[str | InputFile], Awaitable[object]],
    ) -> None:
        """Deliver a Telegram photo through the caller's send operation."""
        ...


class BotPhoto:
    def __init__(self, downloads: IFileDownload) -> None:
        self.downloads = downloads

    async def send(
        self,
        bot_id: int,
        image: str,
        send: Callable[[str | InputFile], Awaitable[object]],
    ) -> None:
        """Send an optional photo without disrupting the underlying message.

        Args:
            bot_id: Local identity of the bot that owns the configured image.
            image: Private media reference or existing HTTPS photo URL.
            send: Telegram photo operation consuming the URL or open stream.

        Returns:
            None. Unavailable photos are skipped and cancellation propagates.
        """
        try:
            reference = TelegramImageReference.parse(image)
            if reference is not None and reference.bot_id == bot_id:
                async with self.downloads.open(reference.file_id) as file:
                    await send(
                        TelegramFileInput(
                            file.metadata.original_name, file.source
                        )
                    )
            elif image.startswith("https://"):
                await send(image)
        except (
            NotFoundException,
            OSError,
            TelegramAPIError,
            ClientDecodeError,
        ):
            pass
