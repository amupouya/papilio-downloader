from aiogram import Bot
from aiogram.enums import ParseMode
from aiogram.types import CallbackQuery, Message
from dishka.integrations.aiogram import FromDishka, inject
from pydantic import ValidationError

from src.apps.core.users.profiles.app.interfaces.reads import IUserProfiles
from src.apps.core.users.settings.app.interfaces.records import (
    IUserSettings,
    IUserSettingsReaderService,
)
from src.apps.core.users.settings.domain.dtos.preferences import (
    UserSettingsPatch,
)
from src.apps.telegram_ui.interaction.app.helper.copy import BotCopy
from src.apps.telegram_ui.interaction.app.interfaces.views import ITelegramHome
from src.apps.telegram_ui.interaction.domain.enums.copy import CopyKey

from .bindings import SettingsPage, SettingsPick
from .ownership import private_message
from .settings_card import SettingsCard


@inject
async def settings_command(
    message: Message,
    local_bot_id: int,
    home: FromDishka[ITelegramHome],
    profiles: FromDishka[IUserProfiles],
    settings: FromDishka[IUserSettingsReaderService],
) -> None:
    """Show the settings belonging to the sender of a private command."""
    actor = message.from_user
    if actor is not None and actor.id == message.chat.id:
        profile = await profiles.find_by_telegram_id(actor.id)
        saved = (
            await settings.read(profile.id) if profile is not None else None
        )
        language = saved.language if saved is not None else None
        appearance = await home.appearance(
            local_bot_id, language or actor.language_code
        )
        if saved is None:
            await message.answer(
                BotCopy.text(appearance, CopyKey.START_REQUIRED)
            )
        else:
            body, keyboard = SettingsCard.overview(appearance, saved)
            await message.answer(
                body, parse_mode=ParseMode.HTML, reply_markup=keyboard
            )


@inject
async def settings_page(
    callback: CallbackQuery,
    callback_data: SettingsPage,
    bot: Bot,
    local_bot_id: int,
    home: FromDishka[ITelegramHome],
    profiles: FromDishka[IUserProfiles],
    settings: FromDishka[IUserSettingsReaderService],
) -> None:
    """Open a settings pane in the account owner's private chat."""
    message = private_message(callback, bot)
    if message is None:
        await callback.answer()
    else:
        actor = callback.from_user
        profile = await profiles.find_by_telegram_id(actor.id)
        saved = (
            await settings.read(profile.id) if profile is not None else None
        )
        language = saved.language if saved is not None else None
        appearance = await home.appearance(
            local_bot_id, language or actor.language_code
        )
        if saved is None:
            await callback.answer(
                BotCopy.text(appearance, CopyKey.START_REQUIRED)[:200],
                show_alert=True,
            )
        else:
            await callback.answer()
            if callback_data.field == "overview":
                body, keyboard = SettingsCard.overview(appearance, saved)
            else:
                body, keyboard = SettingsCard.page(
                    appearance, saved, callback_data.field
                )
            if message.rich_message is not None:
                await message.answer(
                    body, parse_mode=ParseMode.HTML, reply_markup=keyboard
                )
            else:
                await message.edit_text(
                    body, parse_mode=ParseMode.HTML, reply_markup=keyboard
                )


@inject
async def settings_pick(
    callback: CallbackQuery,
    callback_data: SettingsPick,
    bot: Bot,
    local_bot_id: int,
    home: FromDishka[ITelegramHome],
    profiles: FromDishka[IUserProfiles],
    settings: FromDishka[IUserSettings],
) -> None:
    """Validate and apply only the chosen setting to the sender's profile."""
    message = private_message(callback, bot)
    if message is None:
        await callback.answer()
        return

    value = callback_data.value
    if callback_data.field == "language" and value == "auto":
        value = None
    try:
        patch = UserSettingsPatch.model_validate({callback_data.field: value})
    except ValidationError:
        await callback.answer()
    else:
        actor = callback.from_user
        profile = await profiles.find_by_telegram_id(actor.id)
        if profile is None:
            appearance = await home.appearance(
                local_bot_id, actor.language_code
            )
            await callback.answer(
                BotCopy.text(appearance, CopyKey.START_REQUIRED)[:200],
                show_alert=True,
            )
        else:
            saved = await settings.save(profile.id, patch)
            appearance = await home.appearance(
                local_bot_id, saved.language or actor.language_code
            )
            await callback.answer()
            body, keyboard = SettingsCard.overview(appearance, saved)
            await message.edit_text(
                body, parse_mode=ParseMode.HTML, reply_markup=keyboard
            )
