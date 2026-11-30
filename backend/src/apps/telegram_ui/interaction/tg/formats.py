from aiogram import Bot
from aiogram.types import CallbackQuery, Message
from dishka.integrations.aiogram import FromDishka, inject

from src.apps.core.downloader.download.app.interfaces.formats import (
    IDownloadFormatInspection,
)
from src.apps.core.media.formats.domain.enums.format import OutputFormat
from src.apps.core.users.profiles.app.interfaces.reads import IUserProfiles
from src.apps.core.users.settings.app.interfaces.records import IUserSettings
from src.apps.core.users.settings.domain.dtos.preferences import (
    UserSettingsPatch,
)
from src.apps.telegram.appearance.content.app.interfaces.photos import (
    ITelegramPhoto,
)
from src.apps.telegram_ui.deliveries.app.interfaces.records import (
    ITelegramRequests,
)
from src.apps.telegram_ui.interaction.app.helper.copy import BotCopy
from src.apps.telegram_ui.interaction.app.interfaces.views import ITelegramHome
from src.apps.telegram_ui.interaction.domain.enums.copy import CopyKey
from src.apps.telegram_ui.interaction.tg.bindings import (
    DefaultFormatPick,
    DownloadFormatInspect,
    DownloadFormatPick,
)
from src.apps.telegram_ui.interaction.tg.downloads import submit
from src.apps.telegram_ui.interaction.tg.format_cards import FormatCard
from src.apps.telegram_ui.interaction.tg.ownership import private_message
from src.apps.telegram_ui.interaction.tg.presentation import SearchCard


def pending_url(message: Message | None, packed: str) -> str | None:
    """Read the URL only from the bot card that issued the callback."""
    result = None
    if (
        message is not None
        and message.reply_markup is not None
        and any(
            button.callback_data == packed
            for row in message.reply_markup.inline_keyboard
            for button in row
        )
    ):
        result = SearchCard.link(message.entities or (), 0)
    return result


@inject
async def format_pick(
    callback: CallbackQuery,
    callback_data: DownloadFormatPick,
    bot: Bot,
    local_bot_id: int,
    profiles: FromDishka[IUserProfiles],
    requests: FromDishka[ITelegramRequests],
    photos: FromDishka[ITelegramPhoto],
    home: FromDishka[ITelegramHome],
) -> None:
    """Admit one output selection under the original Telegram update key."""
    message = private_message(callback, bot)
    url = pending_url(message, callback_data.pack())
    if message is None or url is None:
        await callback.answer()
        return
    await callback.answer()
    await submit(
        message,
        url,
        callback.from_user.id,
        local_bot_id,
        callback_data.request_id,
        profiles,
        requests,
        photos,
        home,
        output_format=callback_data.output_format,
        replace_prompt=True,
        language_code=callback.from_user.language_code,
    )


@inject
async def format_inspect(
    callback: CallbackQuery,
    callback_data: DownloadFormatInspect,
    bot: Bot,
    local_bot_id: int,
    home: FromDishka[ITelegramHome],
    inspection: FromDishka[IDownloadFormatInspection],
) -> None:
    """Acknowledge the button immediately and update the same pending card."""
    message = private_message(callback, bot)
    url = pending_url(message, callback_data.pack())
    if message is None or url is None:
        await callback.answer()
    else:
        appearance = await home.appearance(
            local_bot_id,
            callback.from_user.language_code,
            telegram_user_id=callback.from_user.id,
        )
        await callback.answer(
            BotCopy.text(appearance, CopyKey.DOWNLOAD_FORMAT_CHECKING)[:200]
        )
        result = await inspection.inspect(url)
        await FormatCard.show_checked(
            message, url, callback_data.request_id, appearance, result
        )


@inject
async def quality_command(
    message: Message,
    local_bot_id: int,
    home: FromDishka[ITelegramHome],
) -> None:
    """Show the available choices for a user's future downloads."""
    actor = message.from_user
    appearance = await home.appearance(
        local_bot_id,
        actor.language_code if actor else None,
        telegram_user_id=actor.id if actor else None,
    )
    await message.answer(
        BotCopy.text(appearance, CopyKey.DOWNLOAD_DEFAULT_PROMPT)[:4096],
        reply_markup=FormatCard.keys(appearance, tuple(OutputFormat)),
    )


@inject
async def default_format_pick(
    callback: CallbackQuery,
    callback_data: DefaultFormatPick,
    bot: Bot,
    local_bot_id: int,
    profiles: FromDishka[IUserProfiles],
    preferences: FromDishka[IUserSettings],
    home: FromDishka[ITelegramHome],
) -> None:
    """Save the default only for the user who owns the private bot chat."""
    message = private_message(callback, bot)
    if message is None:
        await callback.answer()
        return
    profile = await profiles.find_by_telegram_id(callback.from_user.id)
    appearance = await home.appearance(
        local_bot_id,
        callback.from_user.language_code,
        telegram_user_id=callback.from_user.id,
    )
    if profile is None:
        await callback.answer(
            BotCopy.text(appearance, CopyKey.START_REQUIRED)[:200],
            show_alert=True,
        )
    else:
        await preferences.save(
            profile.id,
            UserSettingsPatch.from_output(callback_data.output_format),
        )
        await callback.answer(
            BotCopy.text(appearance, CopyKey.DOWNLOAD_DEFAULT_SAVED)[:200]
        )
