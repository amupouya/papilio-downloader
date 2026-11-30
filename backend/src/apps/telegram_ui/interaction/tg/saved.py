from aiogram import Bot
from aiogram.exceptions import ClientDecodeError, TelegramAPIError
from aiogram.types import CallbackQuery
from dishka.integrations.aiogram import FromDishka, inject

from src.apps.telegram_ui.deliveries.infra.aiogram.saved import FileSaved
from src.apps.telegram_ui.interaction.app.helper.copy import BotCopy
from src.apps.telegram_ui.interaction.app.interfaces.views import ITelegramHome
from src.apps.telegram_ui.interaction.domain.enums.copy import CopyKey
from src.apps.telegram_ui.interaction.tg.ownership import private_message


@inject
async def remove_saved_document(
    callback: CallbackQuery,
    bot: Bot,
    local_bot_id: int,
    home: FromDishka[ITelegramHome],
) -> None:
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
            appearance = await home.appearance(
                local_bot_id,
                callback.from_user.language_code,
                telegram_user_id=callback.from_user.id,
            )
            await callback.answer(
                BotCopy.text(appearance, CopyKey.FILE_DELETE_UNCONFIRMED)[
                    :200
                ],
                show_alert=True,
            )
        else:
            await callback.answer()
    else:
        await callback.answer()
