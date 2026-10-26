import logging
import time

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

logger = logging.getLogger("downloader.inline")
logger.setLevel(logging.INFO)


class InlineSearchUpdates:
    def __init__(self, search: LiveSearch, username: str):
        self.search, self.username = search, username
        self.router = Router(name="inline_search")
        self.router.inline_query.register(self.query)

    async def query(self, query: InlineQuery):
        started = time.monotonic()
        outcome = "guide"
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
                    outcome = "results" if results else "empty"
                    next_offset = cursor(page, request)
                    if not results:
                        label = "چیزی پیدا نشد؛ عبارت دیگری بنویس"
        except DownloadRequestFailed as error:
            outcome = (
                str(error)
                if str(error)
                in {
                    "search_busy",
                    "search_unavailable",
                    "backend_unavailable",
                    "search_expired",
                }
                else "failed"
            )
            label = search_error(str(error))[:64]
        except ValueError:
            outcome = "invalid_query"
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
            logger.warning(
                "inline_answer outcome=telegram_rejected elapsed_ms=%d",
                int((time.monotonic() - started) * 1000),
            )
            if not any(
                x in error.message.lower()
                for x in (
                    "query is too old",
                    "query_id_invalid",
                    "query id is invalid",
                )
            ):
                raise

        else:
            logger.info(
                "inline_answer outcome=%s count=%d elapsed_ms=%d",
                outcome,
                len(results),
                int((time.monotonic() - started) * 1000),
            )
