from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramBadRequest, TelegramNotFound
from aiogram.types import InputRichMessage, Message

from src.apps.telegram.appearance.content.app.interfaces.photos import (
    ITelegramPhoto,
)
from src.apps.telegram_ui.interaction.domain.home import Home

from .photos import send_bot_photo
from .presentation import Menu


async def show_home(
    message: Message, bot_id: int, home: Home, photos: ITelegramPhoto
) -> None:
    if home.cover:
        await send_bot_photo(message, bot_id, home.cover, photos)
    keyboard = Menu.keys(home)
    rich = Menu.rich(home)
    rendered = None
    if rich is not None:
        try:
            rendered = await message.answer_rich(
                InputRichMessage(html=rich), reply_markup=keyboard
            )
        except (TelegramBadRequest, TelegramNotFound):
            pass
    if rendered is None:
        text = Menu.text(home, custom_emoji=True)
        try:
            await message.answer(
                text, parse_mode=ParseMode.HTML, reply_markup=keyboard
            )
        except TelegramBadRequest:
            if "<tg-emoji " not in text:
                raise
            await message.answer(
                Menu.text(home),
                parse_mode=ParseMode.HTML,
                reply_markup=keyboard,
            )
