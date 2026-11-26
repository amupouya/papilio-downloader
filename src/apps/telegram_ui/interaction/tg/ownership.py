from aiogram import Bot
from aiogram.enums import ChatType
from aiogram.types import CallbackQuery, Message


def private_message(callback: CallbackQuery, bot: Bot) -> Message | None:
    message = callback.message
    if (
        isinstance(message, Message)
        and message.chat.type == ChatType.PRIVATE
        and message.chat.id == callback.from_user.id
        and message.from_user
        and message.from_user.id == bot.id
    ):
        result = message
    else:
        result = None
    return result
