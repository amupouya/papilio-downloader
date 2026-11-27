from aiogram.exceptions import TelegramBadRequest
from aiogram.types import Message
from papilio.errors.exceptions import NotFoundException

from src.apps.core.storage.files.app.interfaces.downloads import IFileDownload
from src.apps.telegram_ui.interaction.domain.home import Home
from src.shared.messenger.input_files import TelegramFileInput


async def send_cover(
    message: Message, home: Home, downloads: IFileDownload
) -> None:
    """Send the optional cover without making private storage public."""
    try:
        if home.cover_file_id is not None:
            async with downloads.open(home.cover_file_id) as download:
                await message.answer_photo(
                    TelegramFileInput(
                        download.metadata.original_name, download.source
                    )
                )
        elif home.cover:
            await message.answer_photo(home.cover)
    except (NotFoundException, OSError, TelegramBadRequest):
        # A missing or rejected cover should not hide the bot menu.
        pass
