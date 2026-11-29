from aiogram.types import Message

from src.apps.telegram.appearance.content.app.interfaces.photos import (
    ITelegramPhoto,
)


async def send_bot_photo(
    message: Message,
    bot_id: int,
    image: str,
    photos: ITelegramPhoto,
    *,
    caption: str | None = None,
    timeout: int = 5,
) -> None:
    """Reply with a configured image without blocking a fallback text."""
    await photos.send(
        bot_id,
        image,
        lambda photo: message.answer_photo(
            photo, caption=caption, request_timeout=timeout
        ),
    )
