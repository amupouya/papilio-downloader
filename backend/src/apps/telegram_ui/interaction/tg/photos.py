from aiogram.exceptions import TelegramBadRequest
from aiogram.types import Message
from papilio.errors.exceptions import NotFoundException

from src.apps.core.storage.files.app.interfaces.downloads import IFileDownload
from src.apps.telegram.content.domain.dtos.images import TelegramImageReference
from src.shared.messenger.input_files import TelegramFileInput


async def send_bot_photo(
    message: Message,
    bot_id: int,
    image: str,
    downloads: IFileDownload,
    *,
    caption: str | None = None,
    timeout: int | None = None,
) -> None:
    """Send a private image as an attachment, or fall back to legacy HTTPS."""
    try:
        reference = TelegramImageReference.parse(image)
        if reference is not None and reference.bot_id == bot_id:
            async with downloads.open(reference.file_id) as file:
                await message.answer_photo(
                    TelegramFileInput(
                        file.metadata.original_name, file.source
                    ),
                    caption=caption,
                    request_timeout=timeout,
                )
        elif image.startswith("https://"):
            await message.answer_photo(
                image, caption=caption, request_timeout=timeout
            )
    except (NotFoundException, OSError, TelegramBadRequest):
        # Optional images must not hide the menu or membership controls.
        pass
