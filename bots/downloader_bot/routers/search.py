from uuid import UUID

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command, CommandObject, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, LinkPreviewOptions, Message
from pydantic import ValidationError

from downloader_bot.app.search import ISearchRequests, OfferDownload
from downloader_bot.domain.errors import DownloadRequestFailed
from downloader_bot.domain.links import message_links
from downloader_bot.domain.live_search import selection, selection_link
from downloader_bot.presentation_search import (
    PLATFORMS,
    SEARCH_INTRO,
    platform_picker,
    results_card,
    search_error,
)
from downloader_contracts.search import SearchPlatform, SearchQuery


class SearchState(StatesGroup):
    query = State()


class SearchUpdates:
    def __init__(
        self,
        requests: ISearchRequests,
        offer: OfferDownload,
        inline_enabled: bool = False,
        bot_id: int | None = None,
        username: str | None = None,
    ):
        self.requests, self.offer = requests, offer
        self.inline_enabled, self.bot_id, self.username = (
            inline_enabled,
            bot_id,
            username,
        )
        self.router = Router(name="platform_search")
        self.router.message.filter(F.chat.type == "private")
        self.router.callback_query.filter(F.message.chat.type == "private")
        self.router.message.register(self.start, Command("search"))
        self.router.message.register(
            self.start, CommandStart(deep_link=True, magic=F.args == "search")
        )
        self.router.message.register(
            self.selected_start,
            CommandStart(deep_link=True, magic=F.args.startswith("sp_")),
        )
        if bot_id is not None and username:
            self.router.message.register(
                self.selected_message, F.via_bot.id == bot_id, F.entities
            )

        self.router.callback_query.register(
            self.callback, F.data.startswith("ps:") | (F.data == "menu:search")
        )
        # Slash commands and links continue through the existing routers.
        self.router.message.register(
            self.query,
            StateFilter(SearchState.query),
            F.text,
            ~F.text.startswith("/"),
            ~F.text.func(message_links),
        )

    async def start(self, message: Message, state: FSMContext):
        await state.clear()
        await message.answer(
            SEARCH_INTRO,
            parse_mode="HTML",
            reply_markup=platform_picker(self.inline_enabled),
        )

    async def selected_start(
        self, message: Message, state: FSMContext, command: CommandObject
    ):
        try:
            id, index = selection(command.args or "")
        except ValueError:
            await message.answer(search_error("search_expired"))
            return
        await self.open_selection(message, state, id, index)

    async def selected_message(self, message: Message, state: FSMContext):
        if not self.username:
            return
        link = next(
            (
                entity.url
                for entity in message.entities or []
                if entity.type == "text_link"
                and entity.url
                and "?start=sp_" in entity.url
            ),
            None,
        )
        if link is None:
            return
        try:
            id, index = selection_link(link, self.username)
        except ValueError:
            await message.answer(search_error("search_expired"))
            return
        await self.open_selection(message, state, id, index)

    async def open_selection(
        self, message: Message, state: FSMContext, id: str, index: int
    ):
        if (
            message.from_user is None
            or message.chat.id != message.from_user.id
        ):
            return
        try:
            selected = await self.requests.search_selection(
                message.from_user.id, id, index
            )
            await self.offer(message, state, selected.url)
        except DownloadRequestFailed as error:
            await message.answer(search_error(str(error)))

    async def query(self, message: Message, state: FSMContext):
        if message.from_user is None or message.text is None:
            return
        data = await state.get_data()
        try:
            body = SearchQuery(
                platform=data["search_platform"], query=message.text
            )
        except (ValidationError, KeyError):
            await message.answer(
                "عبارت جست‌وجو باید بین ۲ تا ۲۰۰ نویسه باشد 🔎"
            )
            return
        await state.clear()
        pending = await message.answer("🔎 در حال جست‌وجو…")
        try:
            page = await self.requests.search(message.from_user.id, body)
            text, markup = results_card(page)
            await pending.edit_text(
                text,
                parse_mode="HTML",
                reply_markup=markup,
                link_preview_options=LinkPreviewOptions(is_disabled=True),
            )
        except DownloadRequestFailed as error:
            await pending.edit_text(
                search_error(str(error)),
                reply_markup=platform_picker(self.inline_enabled),
            )

    async def callback(self, callback: CallbackQuery, state: FSMContext):
        message = callback.message
        if (
            not isinstance(message, Message)
            or message.chat.id != callback.from_user.id
        ):
            await callback.answer()
            return
        await callback.answer()
        parts = (callback.data or "").split(":")
        if callback.data in {"ps:home", "menu:search"}:
            await state.clear()
            await message.answer(
                SEARCH_INTRO,
                parse_mode="HTML",
                reply_markup=platform_picker(self.inline_enabled),
            )
            return
        if len(parts) == 3 and parts[1] == "source" and self.inline_enabled:
            await state.clear()
            await message.edit_text(
                SEARCH_INTRO,
                parse_mode="HTML",
                reply_markup=platform_picker(True),
            )
            return
        if len(parts) == 3 and parts[1] == "source":
            try:
                platform = SearchPlatform(parts[2])
            except ValueError:
                return
            await state.clear()
            await state.set_state(SearchState.query)
            await state.update_data(search_platform=platform.value)
            await message.edit_text(
                f"{PLATFORMS[platform]}\n\n"
                "<b>دنبال چی می‌گردی؟</b>\n"
                "نام آهنگ، هنرمند یا موضوع را در یک پیام بنویس.\n\n"
                "<i>بعد از انتخاب نتیجه، کیفیت دانلود را تعیین می‌کنی.</i>",
                parse_mode="HTML",
                reply_markup=platform_picker(self.inline_enabled),
            )
            return
        if len(parts) != 4:
            return
        try:
            id, offset = str(UUID(parts[2])), int(parts[3])
            if parts[1] == "page":
                page = await self.requests.search_page(
                    callback.from_user.id, id, offset
                )
                text, markup = results_card(page)
                # Editing an identical page can be rejected by Telegram.
                if message.text != text:
                    await message.edit_text(
                        text,
                        parse_mode="HTML",
                        reply_markup=markup,
                        link_preview_options=LinkPreviewOptions(
                            is_disabled=True
                        ),
                    )
            elif parts[1] == "pick":
                selected = await self.requests.search_selection(
                    callback.from_user.id, id, offset
                )
                await self.offer(message, state, selected.url)
        except TelegramBadRequest as error:
            if "message is not modified" not in error.message.lower():
                raise
        except DownloadRequestFailed as error:
            await message.answer(search_error(str(error)))
        except ValueError:
            await message.answer(search_error("search_expired"))
