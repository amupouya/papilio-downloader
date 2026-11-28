from html import escape

from aiogram import Bot
from aiogram.enums import MessageEntityType, ParseMode
from aiogram.filters import CommandObject
from aiogram.types import (
    CallbackQuery,
    ForceReply,
    LinkPreviewOptions,
    Message,
)
from dishka.integrations.aiogram import FromDishka, inject
from pydantic import ValidationError

from src.apps.core.downloader.links.domain.errors import LinkError
from src.apps.core.users.profiles.app.interfaces.commands import IUserStart
from src.apps.core.users.profiles.app.interfaces.queries import IUserProfiles
from src.apps.core.users.profiles.domain.dtos.start import BotUserStart
from src.apps.telegram.content.app.interfaces.photos import ITelegramPhoto
from src.apps.telegram.memberships.app.interfaces.records import (
    ITelegramMemberships,
)
from src.apps.telegram_ui.deliveries.app.interfaces.records import (
    ITelegramRequests,
)
from src.apps.telegram_ui.deliveries.domain.requests import DeliveryRequestKey
from src.apps.telegram_ui.interaction.app.interfaces.views import (
    ITelegramHome,
    ITelegramSearch,
)
from src.apps.telegram_ui.interaction.domain.appearance import BotAppearance
from src.apps.telegram_ui.interaction.domain.copy import CopyKey
from src.apps.telegram_ui.interaction.domain.home import Home
from src.apps.telegram_ui.interaction.domain.search import (
    SearchFailure,
    SearchSource,
)
from src.apps.telegram_ui.interaction.tg.bindings import (
    DeliveryPick,
    MenuAction,
    ProviderPick,
    ResultPick,
)
from src.apps.telegram_ui.interaction.tg.ownership import private_message
from src.apps.telegram_ui.interaction.tg.photos import send_bot_photo
from src.apps.telegram_ui.interaction.tg.presentation import (
    DeliveryCard,
    Menu,
    SearchCard,
)
from src.apps.telegram_ui.interaction.tg.promotions import PromotionCard


async def show_home(
    message: Message, bot_id: int, home: Home, photos: ITelegramPhoto
) -> None:
    if home.cover:
        await send_bot_photo(message, bot_id, home.cover, photos)
    await message.answer(
        Menu.text(home),
        parse_mode=ParseMode.HTML,
        reply_markup=Menu.keys(home),
    )


async def show_search_menu(
    message: Message,
    bot_id: int,
    buttons: BotAppearance,
    photos: ITelegramPhoto,
) -> None:
    if cover := buttons.images.get("search"):
        await send_bot_photo(message, bot_id, cover, photos)
    title = escape(buttons.text(CopyKey.SEARCH_HEADING)[:160])
    body = escape(buttons.text(CopyKey.SEARCH_MENU)[:3700])
    await message.answer(
        f"🔎 <b>{title}</b>\n\n{body}",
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
        await message.answer(buttons.text(CopyKey.SEARCH_INVALID)[:4096])
    else:
        if isinstance(hits, SearchFailure):
            await message.answer(
                buttons.text(CopyKey.SEARCH_UNAVAILABLE)[:4096],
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
                buttons.text(CopyKey.SEARCH_EMPTY)[:4096],
                reply_markup=SearchCard.pick(buttons),
            )


async def submit(
    message: Message,
    text: str,
    user_id: int,
    bot_id: int,
    update_id: int,
    profiles: IUserProfiles,
    requests: ITelegramRequests,
    photos: ITelegramPhoto,
    home: ITelegramHome,
) -> None:
    profile = await profiles.find_by_telegram_id(user_id)
    if profile is None:
        buttons = await home.appearance(bot_id)
        await message.answer(buttons.text(CopyKey.START_REQUIRED)[:4096])
        return
    try:
        submission = await requests.submit(
            bot_id, profile, DeliveryRequestKey("update", update_id), text
        )
    except LinkError:
        buttons = await home.appearance(bot_id)
        await message.answer(buttons.text(CopyKey.LINKS_INVALID)[:4096])
    else:
        buttons = await home.appearance(bot_id)
        if submission.membership is not None:
            await PromotionCard.show(
                message, bot_id, submission.membership, photos, buttons
            )
        elif (result := submission.admission) is not None:
            keys = (
                DeliveryCard.key(result.id, buttons)
                if result.accepted
                else SearchCard.pick(buttons)
            )
            if result.accepted and (cover := buttons.images.get("download")):
                await send_bot_photo(message, bot_id, cover, photos)
            await message.answer(
                DeliveryCard.accepted(result, buttons),
                parse_mode=ParseMode.HTML,
                reply_markup=keys,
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
        message, local_bot_id, await home.read(local_bot_id), photos
    )


@inject
async def help_command(
    message: Message,
    local_bot_id: int,
    home: FromDishka[ITelegramHome],
    photos: FromDishka[ITelegramPhoto],
) -> None:
    view = await home.read(local_bot_id)
    if cover := view.appearance.images.get("help"):
        await send_bot_photo(message, local_bot_id, cover, photos)
    await message.answer(
        Menu.help(view),
        parse_mode=ParseMode.HTML,
        reply_markup=Menu.back(view.appearance),
    )


@inject
async def search_command(
    message: Message,
    command: CommandObject,
    local_bot_id: int,
    search: FromDishka[ITelegramSearch],
    home: FromDishka[ITelegramHome],
    photos: FromDishka[ITelegramPhoto],
) -> None:
    buttons = await home.appearance(local_bot_id)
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
        buttons = await home.appearance(local_bot_id)
        await show_search(message, source, text, search, buttons)
    else:
        links = [
            item.url
            for item in (message.entities or message.caption_entities or ())
            if item.type == MessageEntityType.TEXT_LINK and item.url
        ]
        text = " ".join((text, *links))
        await submit(
            message,
            text,
            user.id,
            local_bot_id,
            update_id,
            profiles,
            requests,
            photos,
            home,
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
    if callback_data.action == "search":
        buttons = await home.appearance(local_bot_id)
        await show_search_menu(message, local_bot_id, buttons, photos)
    elif callback_data.action == "membership":
        result = await memberships.check(
            local_bot_id, callback.from_user.id, refresh=True
        )
        buttons = await home.appearance(local_bot_id)
        if result.allowed:
            await message.answer(
                "✅ " + buttons.text(CopyKey.MEMBERSHIP_CONFIRMED)[:3800]
            )
        else:
            await PromotionCard.show(
                message, local_bot_id, result, photos, buttons
            )
    else:
        view = await home.read(local_bot_id)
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
        appearance = await home.appearance(local_bot_id)
        if cover := appearance.images.get(
            f"search_{callback_data.source.value}"
        ):
            await send_bot_photo(message, local_bot_id, cover, photos)
        await message.answer(
            SearchCard.prompt(callback_data.source, appearance),
            reply_markup=ForceReply(
                input_field_placeholder=appearance.text(
                    CopyKey.SEARCH_PLACEHOLDER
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
) -> None:
    message = private_message(callback, bot)
    url = (
        SearchCard.link(message.entities or (), callback_data.index)
        if message
        else None
    )
    if message is None or url is None:
        appearance = await home.appearance(local_bot_id)
        await callback.answer(
            appearance.text(CopyKey.RESULT_UNAVAILABLE)[:200], show_alert=True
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
    appearance = await home.appearance(local_bot_id)
    text = (
        DeliveryCard.status(check, appearance)
        if check
        else appearance.text(CopyKey.REQUEST_UNAVAILABLE)[:200]
    )
    await callback.answer(text, show_alert=True)
