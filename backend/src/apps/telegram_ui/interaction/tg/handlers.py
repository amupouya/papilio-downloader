from html import escape

from aiogram import Bot
from aiogram.enums import ParseMode
from aiogram.filters import CommandObject
from aiogram.types import (
    CallbackQuery,
    ForceReply,
    LinkPreviewOptions,
    Message,
)
from dishka.integrations.aiogram import FromDishka, inject
from pydantic import ValidationError

from src.apps.core.downloader.links.app.interfaces.formats import (
    IFormatOptions,
)
from src.apps.core.users.profiles.app.interfaces.reads import IUserProfiles
from src.apps.core.users.profiles.app.interfaces.writes import IUserStart
from src.apps.core.users.profiles.domain.dtos.start import BotUserStart
from src.apps.telegram.appearance.content.app.interfaces.photos import (
    ITelegramPhoto,
)
from src.apps.telegram.audience.memberships.app.helper.access import (
    PromotionAccess,
)
from src.apps.telegram.audience.memberships.app.interfaces.records import (
    ITelegramMemberships,
)
from src.apps.telegram_ui.deliveries.app.interfaces.records import (
    ITelegramRequests,
)
from src.apps.telegram_ui.interaction.app.helper.copy import BotCopy
from src.apps.telegram_ui.interaction.app.interfaces.views import (
    ITelegramHome,
    ITelegramSearch,
)
from src.apps.telegram_ui.interaction.domain.enums.copy import CopyKey
from src.apps.telegram_ui.interaction.domain.enums.search import (
    SearchFailure,
    SearchSource,
)
from src.apps.telegram_ui.interaction.domain.models.appearance import (
    BotAppearance,
)
from src.apps.telegram_ui.interaction.tg.bindings import (
    DeliveryPick,
    MenuAction,
    ProviderPick,
    ResultPick,
)
from src.apps.telegram_ui.interaction.tg.downloads import download_text, submit
from src.apps.telegram_ui.interaction.tg.home import show_home, show_sources
from src.apps.telegram_ui.interaction.tg.ownership import private_message
from src.apps.telegram_ui.interaction.tg.photos import send_bot_photo
from src.apps.telegram_ui.interaction.tg.presentation import (
    DeliveryCard,
    Menu,
    SearchCard,
)
from src.apps.telegram_ui.interaction.tg.promotions import PromotionCard


async def show_search_menu(
    message: Message,
    bot_id: int,
    buttons: BotAppearance,
    photos: ITelegramPhoto,
) -> None:
    if cover := buttons.images.get("search"):
        await send_bot_photo(message, bot_id, cover, photos)
    title = escape(BotCopy.text(buttons, CopyKey.SEARCH_HEADING)[:160])
    body = escape(BotCopy.text(buttons, CopyKey.SEARCH_MENU)[:3700])
    await message.answer(
        f"<b>{title}</b>\n\n{body}",
        parse_mode=ParseMode.HTML,
        reply_markup=SearchCard.pick(buttons),
    )


async def show_search(
    message: Message,
    source: SearchSource,
    text: str,
    search: ITelegramSearch,
    buttons: BotAppearance,
) -> None:
    try:
        hits = await search.find(source, text)
    except ValidationError:
        await message.answer(
            BotCopy.text(buttons, CopyKey.SEARCH_INVALID)[:4096]
        )
    else:
        if isinstance(hits, SearchFailure):
            await message.answer(
                BotCopy.text(buttons, CopyKey.SEARCH_UNAVAILABLE)[:4096],
                reply_markup=SearchCard.pick(buttons),
            )
        elif hits:
            await message.answer(
                SearchCard.text(SearchCard.labels[source], hits, buttons),
                parse_mode=ParseMode.HTML,
                link_preview_options=LinkPreviewOptions(is_disabled=True),
                reply_markup=SearchCard.actions(len(hits), buttons),
            )
        else:
            await message.answer(
                BotCopy.text(buttons, CopyKey.SEARCH_EMPTY)[:4096],
                reply_markup=SearchCard.pick(buttons),
            )


@inject
async def start(
    message: Message,
    local_bot_id: int,
    starts: FromDishka[IUserStart],
    home: FromDishka[ITelegramHome],
    photos: FromDishka[ITelegramPhoto],
) -> None:
    user = message.from_user
    if user is None or user.is_bot or user.id != message.chat.id:
        return
    await starts.register(
        BotUserStart(
            telegram_user_id=user.id,
            first_name=user.first_name,
            last_name=user.last_name,
            username=user.username,
        )
    )
    await show_home(
        message,
        local_bot_id,
        await home.read(
            local_bot_id, user.language_code, telegram_user_id=user.id
        ),
        photos,
    )


@inject
async def help_command(
    message: Message,
    local_bot_id: int,
    home: FromDishka[ITelegramHome],
    photos: FromDishka[ITelegramPhoto],
) -> None:
    actor = message.from_user
    language = actor.language_code if actor else None
    view = await home.read(
        local_bot_id, language, telegram_user_id=actor.id if actor else None
    )
    if cover := view.appearance.images.get("help"):
        await send_bot_photo(message, local_bot_id, cover, photos)
    await message.answer(
        Menu.help(view),
        parse_mode=ParseMode.HTML,
        reply_markup=Menu.back(view.appearance),
    )


@inject
async def sources_command(
    message: Message,
    local_bot_id: int,
    home: FromDishka[ITelegramHome],
    photos: FromDishka[ITelegramPhoto],
) -> None:
    """Open the source catalogue for the language of the current chat."""
    actor = message.from_user
    language = actor.language_code if actor else None
    appearance = await home.appearance(
        local_bot_id, language, telegram_user_id=actor.id if actor else None
    )
    await show_sources(message, local_bot_id, appearance, photos)


@inject
async def search_command(
    message: Message,
    command: CommandObject,
    local_bot_id: int,
    search: FromDishka[ITelegramSearch],
    home: FromDishka[ITelegramHome],
    photos: FromDishka[ITelegramPhoto],
) -> None:
    actor = message.from_user
    language = actor.language_code if actor else None
    buttons = await home.appearance(
        local_bot_id, language, telegram_user_id=actor.id if actor else None
    )
    if command.args:
        await show_search(
            message, SearchSource.YOUTUBE, command.args, search, buttons
        )
    else:
        await show_search_menu(message, local_bot_id, buttons, photos)


@inject
async def input_message(
    message: Message,
    bot: Bot,
    local_bot_id: int,
    update_id: int,
    profiles: FromDishka[IUserProfiles],
    requests: FromDishka[ITelegramRequests],
    search: FromDishka[ITelegramSearch],
    photos: FromDishka[ITelegramPhoto],
    home: FromDishka[ITelegramHome],
    formats: FromDishka[IFormatOptions],
) -> None:
    user = message.from_user
    if user is None or user.is_bot or user.id != message.chat.id:
        return
    text = message.text or message.caption or ""
    parent = message.reply_to_message
    source = (
        SearchCard.source_from_prompt(parent.text)
        if (
            parent
            and parent.from_user
            and parent.from_user.id == bot.id
            and parent.text
        )
        else None
    )
    if source is not None:
        buttons = await home.appearance(
            local_bot_id, user.language_code, telegram_user_id=user.id
        )
        await show_search(message, source, text, search, buttons)
    else:
        await submit(
            message,
            download_text(message),
            user.id,
            local_bot_id,
            update_id,
            profiles,
            requests,
            photos,
            home,
            formats=formats,
            language_code=user.language_code,
        )


@inject
async def menu_action(
    callback: CallbackQuery,
    callback_data: MenuAction,
    bot: Bot,
    local_bot_id: int,
    home: FromDishka[ITelegramHome],
    memberships: FromDishka[ITelegramMemberships],
    photos: FromDishka[ITelegramPhoto],
) -> None:
    message = private_message(callback, bot)
    await callback.answer()
    if message is None:
        return
    language = callback.from_user.language_code
    if callback_data.action == "search":
        buttons = await home.appearance(
            local_bot_id, language, telegram_user_id=callback.from_user.id
        )
        await show_search_menu(message, local_bot_id, buttons, photos)
    elif callback_data.action == "sources":
        appearance = await home.appearance(
            local_bot_id, language, telegram_user_id=callback.from_user.id
        )
        await show_sources(message, local_bot_id, appearance, photos)
    elif callback_data.action == "membership":
        result = await memberships.check(
            local_bot_id, callback.from_user.id, refresh=True
        )
        buttons = await home.appearance(
            local_bot_id, language, telegram_user_id=callback.from_user.id
        )
        if PromotionAccess.allowed(result):
            await message.answer(
                BotCopy.text(buttons, CopyKey.MEMBERSHIP_CONFIRMED)[:3800]
            )
        else:
            await PromotionCard.show(
                message, local_bot_id, result, photos, buttons
            )
    else:
        view = await home.read(
            local_bot_id, language, telegram_user_id=callback.from_user.id
        )
        if callback_data.action == "home":
            await show_home(message, local_bot_id, view, photos)
        else:
            if cover := view.appearance.images.get("help"):
                await send_bot_photo(message, local_bot_id, cover, photos)
            await message.answer(
                Menu.help(view),
                parse_mode=ParseMode.HTML,
                reply_markup=Menu.back(view.appearance),
            )


@inject
async def provider_pick(
    callback: CallbackQuery,
    callback_data: ProviderPick,
    bot: Bot,
    local_bot_id: int,
    home: FromDishka[ITelegramHome],
    photos: FromDishka[ITelegramPhoto],
) -> None:
    message = private_message(callback, bot)
    await callback.answer()
    if message is not None:
        appearance = await home.appearance(
            local_bot_id,
            callback.from_user.language_code,
            telegram_user_id=callback.from_user.id,
        )
        if cover := appearance.images.get(
            f"search_{callback_data.source.value}"
        ):
            await send_bot_photo(message, local_bot_id, cover, photos)
        await message.answer(
            SearchCard.prompt(callback_data.source, appearance),
            reply_markup=ForceReply(
                input_field_placeholder=BotCopy.text(
                    appearance, CopyKey.SEARCH_PLACEHOLDER
                )[:64]
            ),
        )


@inject
async def result_pick(
    callback: CallbackQuery,
    callback_data: ResultPick,
    bot: Bot,
    local_bot_id: int,
    update_id: int,
    profiles: FromDishka[IUserProfiles],
    requests: FromDishka[ITelegramRequests],
    photos: FromDishka[ITelegramPhoto],
    home: FromDishka[ITelegramHome],
    formats: FromDishka[IFormatOptions],
) -> None:
    message = private_message(callback, bot)
    url = (
        SearchCard.link(message.entities or (), callback_data.index)
        if message
        else None
    )
    if message is None or url is None:
        appearance = await home.appearance(
            local_bot_id,
            callback.from_user.language_code,
            telegram_user_id=callback.from_user.id,
        )
        await callback.answer(
            BotCopy.text(appearance, CopyKey.RESULT_UNAVAILABLE)[:200],
            show_alert=True,
        )
        return
    await callback.answer()
    await submit(
        message,
        url,
        callback.from_user.id,
        local_bot_id,
        update_id,
        profiles,
        requests,
        photos,
        home,
        formats=formats,
        language_code=callback.from_user.language_code,
    )


@inject
async def delivery_pick(
    callback: CallbackQuery,
    callback_data: DeliveryPick,
    bot: Bot,
    local_bot_id: int,
    profiles: FromDishka[IUserProfiles],
    requests: FromDishka[ITelegramRequests],
    home: FromDishka[ITelegramHome],
) -> None:
    message = private_message(callback, bot)
    profile = (
        await profiles.find_by_telegram_id(callback.from_user.id)
        if message
        else None
    )
    check = (
        await requests.check(local_bot_id, profile.id, callback_data.id)
        if profile
        else None
    )
    appearance = await home.appearance(
        local_bot_id,
        callback.from_user.language_code,
        telegram_user_id=callback.from_user.id,
    )
    text = (
        DeliveryCard.status(check, appearance)
        if check
        else BotCopy.text(appearance, CopyKey.REQUEST_UNAVAILABLE)[:200]
    )
    await callback.answer(text, show_alert=True)
