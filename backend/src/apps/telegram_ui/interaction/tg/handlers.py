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
from src.apps.core.storage.files.app.interfaces.downloads import IFileDownload
from src.apps.core.users.profiles.app.interfaces.commands import IUserStart
from src.apps.core.users.profiles.app.interfaces.queries import IUserProfiles
from src.apps.core.users.profiles.domain.dtos.start import BotUserStart
from src.apps.telegram.buttons.app.interfaces.records import ITelegramButtons
from src.apps.telegram.buttons.domain.results.appearance import (
    ButtonAppearances,
)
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
    message: Message, bot_id: int, home: Home, downloads: IFileDownload
) -> None:
    if home.cover:
        await send_bot_photo(message, bot_id, home.cover, downloads)
    await message.answer(
        Menu.text(home),
        parse_mode=ParseMode.HTML,
        reply_markup=Menu.keys(home),
    )


async def show_search_menu(
    message: Message, buttons: ButtonAppearances
) -> None:
    await message.answer(
        "🔎 <b>جست‌وجوی رسانه</b>\n\nاز کدام منبع شروع کنیم؟",
        parse_mode=ParseMode.HTML,
        reply_markup=SearchCard.pick(buttons),
    )


async def show_search(
    message: Message,
    source: SearchSource,
    text: str,
    search: ITelegramSearch,
    buttons: ButtonAppearances,
) -> None:
    try:
        hits = await search.find(source, text)
    except ValidationError:
        await message.answer("عبارت جست‌وجو باید بین ۱ تا ۲۰۰ نویسه باشد.")
    else:
        if isinstance(hits, SearchFailure):
            await message.answer(
                "جست‌وجو در این منبع فعلاً در دسترس نیست.",
                reply_markup=SearchCard.pick(buttons),
            )
        elif hits:
            await message.answer(
                SearchCard.text(SearchCard.labels[source], hits),
                parse_mode=ParseMode.HTML,
                link_preview_options=LinkPreviewOptions(is_disabled=True),
                reply_markup=SearchCard.actions(len(hits), buttons),
            )
        else:
            await message.answer(
                "نتیجه‌ای پیدا نشد. یک عبارت یا منبع دیگر را امتحان کن.",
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
    downloads: IFileDownload,
    appearances: ITelegramButtons,
) -> None:
    profile = await profiles.find_by_telegram_id(user_id)
    if profile is None:
        await message.answer(
            "برای شروع یک‌بار /start را بزن، بعد لینک را بفرست."
        )
        return
    try:
        submission = await requests.submit(
            bot_id, profile, DeliveryRequestKey("update", update_id), text
        )
    except LinkError:
        await message.answer(
            "لینک‌ها قابل خواندن نبودند. دوباره با لینک‌های کمتری بفرست."
        )
    else:
        buttons = await appearances.appearances(bot_id)
        if submission.membership is not None:
            await PromotionCard.show(
                message, bot_id, submission.membership, downloads, buttons
            )
        elif (result := submission.admission) is not None:
            keys = (
                DeliveryCard.key(result.id, buttons)
                if result.accepted
                else SearchCard.pick(buttons)
            )
            await message.answer(
                DeliveryCard.accepted(result),
                parse_mode=ParseMode.HTML,
                reply_markup=keys,
            )


@inject
async def start(
    message: Message,
    local_bot_id: int,
    starts: FromDishka[IUserStart],
    home: FromDishka[ITelegramHome],
    downloads: FromDishka[IFileDownload],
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
        message, local_bot_id, await home.read(local_bot_id), downloads
    )


@inject
async def help_command(
    message: Message,
    local_bot_id: int,
    home: FromDishka[ITelegramHome],
) -> None:
    view = await home.read(local_bot_id)
    await message.answer(
        Menu.help(view),
        parse_mode=ParseMode.HTML,
        reply_markup=Menu.back(view.buttons),
    )


@inject
async def search_command(
    message: Message,
    command: CommandObject,
    local_bot_id: int,
    search: FromDishka[ITelegramSearch],
    appearances: FromDishka[ITelegramButtons],
) -> None:
    buttons = await appearances.appearances(local_bot_id)
    if command.args:
        await show_search(
            message, SearchSource.YOUTUBE, command.args, search, buttons
        )
    else:
        await show_search_menu(message, buttons)


@inject
async def input_message(
    message: Message,
    bot: Bot,
    local_bot_id: int,
    update_id: int,
    profiles: FromDishka[IUserProfiles],
    requests: FromDishka[ITelegramRequests],
    search: FromDishka[ITelegramSearch],
    downloads: FromDishka[IFileDownload],
    appearances: FromDishka[ITelegramButtons],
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
        buttons = await appearances.appearances(local_bot_id)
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
            downloads,
            appearances,
        )


@inject
async def menu_action(
    callback: CallbackQuery,
    callback_data: MenuAction,
    bot: Bot,
    local_bot_id: int,
    home: FromDishka[ITelegramHome],
    memberships: FromDishka[ITelegramMemberships],
    downloads: FromDishka[IFileDownload],
    appearances: FromDishka[ITelegramButtons],
) -> None:
    message = private_message(callback, bot)
    await callback.answer()
    if message is None:
        return
    if callback_data.action == "search":
        buttons = await appearances.appearances(local_bot_id)
        await show_search_menu(message, buttons)
    elif callback_data.action == "membership":
        result = await memberships.check(
            local_bot_id, callback.from_user.id, refresh=True
        )
        if result.allowed:
            await message.answer(
                "✅ عضویت تأیید شد. لینک را دوباره بفرست "
                "یا نتیجهٔ جست‌وجو را انتخاب کن."
            )
        else:
            buttons = await appearances.appearances(local_bot_id)
            await PromotionCard.show(
                message, local_bot_id, result, downloads, buttons
            )
    else:
        view = await home.read(local_bot_id)
        if callback_data.action == "home":
            await show_home(message, local_bot_id, view, downloads)
        else:
            await message.answer(
                Menu.help(view),
                parse_mode=ParseMode.HTML,
                reply_markup=Menu.back(view.buttons),
            )


async def provider_pick(
    callback: CallbackQuery, callback_data: ProviderPick, bot: Bot
) -> None:
    message = private_message(callback, bot)
    await callback.answer()
    if message is not None:
        await message.answer(
            SearchCard.prompt(callback_data.source),
            reply_markup=ForceReply(input_field_placeholder="عبارت جست‌وجو…"),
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
    downloads: FromDishka[IFileDownload],
    appearances: FromDishka[ITelegramButtons],
) -> None:
    message = private_message(callback, bot)
    url = (
        SearchCard.link(message.entities or (), callback_data.index)
        if message
        else None
    )
    if message is None or url is None:
        await callback.answer("این نتیجه در دسترس نیست.", show_alert=True)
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
        downloads,
        appearances,
    )


@inject
async def delivery_pick(
    callback: CallbackQuery,
    callback_data: DeliveryPick,
    bot: Bot,
    local_bot_id: int,
    profiles: FromDishka[IUserProfiles],
    requests: FromDishka[ITelegramRequests],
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
    text = (
        DeliveryCard.status(check) if check else "این درخواست در دسترس نیست."
    )
    await callback.answer(text, show_alert=True)
