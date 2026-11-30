from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramBadRequest, TelegramNotFound
from aiogram.types import InlineKeyboardMarkup, InputRichMessage, Message

from src.apps.telegram.appearance.content.app.interfaces.photos import (
    ITelegramPhoto,
)
from src.apps.telegram.appearance.content.domain.locales import TelegramLocale
from src.apps.telegram_ui.interaction.domain.appearance import BotAppearance
from src.apps.telegram_ui.interaction.domain.home import Home

from .photos import send_bot_photo
from .presentation import Menu


async def send_rich(
    message: Message,
    keyboard: InlineKeyboardMarkup,
    content: str | None,
    locale: TelegramLocale,
) -> bool:
    """Send a native Telegram table when the Bot API accepts it."""
    sent = False
    if content is not None:
        try:
            await message.answer_rich(
                InputRichMessage(
                    html=content,
                    is_rtl=locale is TelegramLocale.PERSIAN or None,
                ),
                reply_markup=keyboard,
            )
            sent = True
        except (TelegramBadRequest, TelegramNotFound):
            pass
    return sent


async def show_home(
    message: Message, bot_id: int, home: Home, photos: ITelegramPhoto
) -> None:
    if home.cover:
        await send_bot_photo(message, bot_id, home.cover, photos)
    keyboard = Menu.keys(home)
    if not await send_rich(
        message, keyboard, Menu.rich(home), home.appearance.locale
    ):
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


async def show_sources(
    message: Message,
    bot_id: int,
    appearance: BotAppearance,
    photos: ITelegramPhoto,
) -> None:
    """Show the source catalogue with a route back to the bot menu."""
    if cover := appearance.images.get("sources"):
        await send_bot_photo(message, bot_id, cover, photos)
    keyboard = Menu.back(appearance)
    if not await send_rich(
        message, keyboard, Menu.rich_sources(appearance), appearance.locale
    ):
        await message.answer(
            Menu.sources(appearance),
            parse_mode=ParseMode.HTML,
            reply_markup=keyboard,
        )
