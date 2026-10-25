from aiogram import Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import (
    InlineQuery,
    InlineQueryResultsButton,
    InlineQueryResultUnion,
)

from downloader_bot.app.live_search import LiveSearch
from downloader_bot.domain.errors import DownloadRequestFailed
from downloader_bot.domain.live_search import cursor, term
from downloader_bot.presentation_search import inline_results, search_error


class InlineSearchUpdates:
    def __init__(self, search: LiveSearch, username: str):
        self.search, self.username = search, username
        self.router = Router(name="inline_search")
        self.router.inline_query.register(self.query)

    async def query(self, query: InlineQuery):
        results: list[InlineQueryResultUnion] = []
        next_offset = ""
        label = "🔎 انتخاب منبع و راهنمای جست‌وجو"
        try:
            request = term(query.query)
            if request is not None:
                page = await self.search.page(
                    query.from_user.id, query.id, request, query.offset
                )
                if page is not None:
                    results.extend(inline_results(page, self.username))
                    next_offset = cursor(page, request)
                    if not results:
                        label = "چیزی پیدا نشد؛ عبارت دیگری بنویس"
        except DownloadRequestFailed as error:
            label = search_error(str(error))[:64]
        except ValueError:
            label = "عبارت تازه‌ای بنویس؛ نتیجهٔ قبلی منقضی شده"
        try:
            await query.answer(
                results,
                cache_time=1,
                is_personal=True,
                next_offset=next_offset,
                button=InlineQueryResultsButton(
                    text=label, start_parameter="search"
                ),
            )
        except TelegramBadRequest as error:
            if not any(
                x in error.message.lower()
                for x in (
                    "query is too old",
                    "query_id_invalid",
                    "query id is invalid",
                )
            ):
                raise
