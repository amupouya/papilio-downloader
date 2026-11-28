from hashlib import sha256
from html import escape

from aiogram.enums import ParseMode
from aiogram.types import (
    InlineQuery,
    InlineQueryResultArticle,
    InlineQueryResultUnion,
    InputTextMessageContent,
    LinkPreviewOptions,
)
from dishka.integrations.aiogram import FromDishka, inject
from pydantic import ValidationError

from src.apps.telegram_ui.interaction.app.interfaces.views import (
    ITelegramSearch,
)
from src.apps.telegram_ui.interaction.domain.search import (
    SearchFailure,
    SearchSource,
)


@inject
async def inline_search(
    query: InlineQuery, search: FromDishka[ITelegramSearch]
) -> None:
    """Share original media links from inline search on bots that enable it."""
    text = query.query.strip()
    source = SearchSource.YOUTUBE
    prefix, separator, remainder = text.partition(":")
    if separator:
        selected = next(
            (item for item in SearchSource if item == prefix.lower()), None
        )
        if selected is not None:
            source, text = selected, remainder.strip()
    results: list[InlineQueryResultUnion] = []
    if text:
        try:
            hits = await search.find(source, text)
        except ValidationError:
            hits = ()
        for index, item in enumerate(
            () if isinstance(hits, SearchFailure) else hits
        ):
            title = item.title[:120]
            url = escape(item.url, quote=True)
            item_id = sha256(f"{index}:{item.url}".encode()).hexdigest()
            results.append(
                InlineQueryResultArticle(
                    id=item_id,
                    title=title,
                    description=item.artist or source.value,
                    input_message_content=InputTextMessageContent(
                        message_text=(
                            f"<b>{escape(title)}</b>\n"
                            f'<a href="{url}">لینک رسانه</a>'
                        ),
                        parse_mode=ParseMode.HTML,
                        link_preview_options=LinkPreviewOptions(
                            is_disabled=True
                        ),
                    ),
                )
            )
    await query.answer(results, is_personal=True, cache_time=30)
