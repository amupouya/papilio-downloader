from aiogram import Bot
from aiogram.exceptions import ClientDecodeError, TelegramAPIError
from aiogram.types import CallbackQuery

from src.apps.telegram_ui.deliveries.infra.aiogram.saved import FileSaved
from src.apps.telegram_ui.interaction.tg.ownership import private_message


async def remove_saved_document(callback: CallbackQuery, bot: Bot) -> None:
    """Delete the outgoing document confirmed by its private recipient."""
    message = private_message(callback, bot)
    if (
        message is not None
        and message.document is not None
        and message.reply_markup is not None
        and any(
            button.callback_data == FileSaved().pack()
            for row in message.reply_markup.inline_keyboard
            for button in row
        )
    ):
        try:
            await message.delete()
        except (TelegramAPIError, ClientDecodeError):
            await callback.answer(
                "حذف فایل در تلگرام تأیید نشد.", show_alert=True
            )
        else:
            await callback.answer()
    else:
        await callback.answer()
