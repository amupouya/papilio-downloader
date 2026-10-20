"""Telegram photo/text rendering for navigation screens."""

from aiogram.exceptions import TelegramBadRequest
from aiogram.types import InputMediaPhoto, Message

from downloader_bot.domain.screens import Screen
from downloader_bot.infra.reports import report_photo
from downloader_bot.infra.telegram import keyboard
from downloader_bot.resources import artwork


async def answer_screen(message: Message, screen: Screen) -> None:
    if screen.report is not None or screen.artwork is not None:
        await message.answer_photo(
            await report_photo(screen.report)
            if screen.report is not None
            else artwork(screen.artwork or "header"),
            caption=screen.text,
            parse_mode="HTML",
            reply_markup=keyboard(screen),
        )
    else:
        await message.answer(
            screen.text, parse_mode="HTML", reply_markup=keyboard(screen)
        )


async def edit_screen(message: Message, screen: Screen) -> None:
    try:
        if message.photo:
            if screen.report is not None or screen.artwork is not None:
                await message.edit_media(
                    InputMediaPhoto(
                        media=await report_photo(screen.report)
                        if screen.report is not None
                        else artwork(screen.artwork or "header"),
                        caption=screen.text,
                        parse_mode="HTML",
                    ),
                    reply_markup=keyboard(screen),
                )
            else:
                await message.edit_caption(
                    caption=screen.text,
                    parse_mode="HTML",
                    reply_markup=keyboard(screen),
                )
        else:
            await message.edit_text(
                screen.text, parse_mode="HTML", reply_markup=keyboard(screen)
            )
    except TelegramBadRequest as error:
        if "message is not modified" not in str(error).lower():
            raise


async def navigate_screen(message: Message, screen: Screen) -> None:
    """Keep delivered files intact when their buttons open navigation."""
    if message.audio or message.video or message.document or message.animation:
        await answer_screen(message, screen)
    else:
        await edit_screen(message, screen)
