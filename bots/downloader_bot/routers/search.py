from uuid import UUID

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, LinkPreviewOptions, Message
from pydantic import ValidationError

from downloader_bot.app.search import ISearchRequests, OfferDownload
from downloader_bot.domain.errors import DownloadRequestFailed
from downloader_bot.presentation_search import (
    PLATFORMS,
    platform_picker,
    results_card,
    search_error,
)
from downloader_contracts.search import SearchPlatform, SearchQuery


class SearchState(StatesGroup):
    query = State()


class SearchUpdates:
    def __init__(self, requests: ISearchRequests, offer: OfferDownload):
        self.requests, self.offer = requests, offer
        self.router = Router(name="platform_search")
        self.router.message.filter(F.chat.type == "private")
        self.router.callback_query.filter(F.message.chat.type == "private")
        self.router.message.register(self.start, Command("search"))
        self.router.callback_query.register(
            self.callback, F.data.startswith("ps:") | (F.data == "menu:search")
        )
        # Slash commands and links continue through the existing routers.
        self.router.message.register(
            self.query,
            StateFilter(SearchState.query),
            F.text,
            ~F.text.startswith("/"),
            ~F.text.contains("http"),
        )

    async def start(self, message: Message, state: FSMContext):
        await state.clear()
        await message.answer(
            "🔎 <b>کجا بگردیم؟</b>\n\n"
            "سرویس را انتخاب کن، بعد نام یا عبارت را بنویس.",
            parse_mode="HTML",
            reply_markup=platform_picker(),
        )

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
                search_error(str(error)), reply_markup=platform_picker()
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
                "🔎 <b>کجا بگردیم؟</b>",
                parse_mode="HTML",
                reply_markup=platform_picker(),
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
            await message.answer(
                f"{PLATFORMS[platform]}\nنام آهنگ، ویدیو یا موضوع را بنویس ✨"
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
