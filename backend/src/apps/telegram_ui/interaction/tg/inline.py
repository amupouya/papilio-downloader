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
    ITelegramHome,
    ITelegramSearch,
)
from src.apps.telegram_ui.interaction.domain.copy import CopyKey
from src.apps.telegram_ui.interaction.domain.search import (
    SearchFailure,
    SearchSource,
)


@inject
async def inline_search(
    query: InlineQuery,
    local_bot_id: int,
    search: FromDishka[ITelegramSearch],
    home: FromDishka[ITelegramHome],
) -> None:
    """Share original media links from inline search on bots that enable it."""
    text = query.query.strip()
    source = SearchSource.YOUTUBE
    prefix, separator, remainder = text.partition(":")
    if separator:
        prefix = prefix.lower()
        for candidate in SearchSource:
            if candidate == prefix:
                source, text = candidate, remainder.strip()
                break
    results: list[InlineQueryResultUnion] = []
    if text:
        appearance = await home.appearance(
            local_bot_id,
            query.from_user.language_code,
            telegram_user_id=query.from_user.id,
        )
        link_title = escape(appearance.text(CopyKey.INLINE_LINK)[:160])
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
                            f'<a href="{url}">{link_title}</a>'
                        ),
                        parse_mode=ParseMode.HTML,
                        link_preview_options=LinkPreviewOptions(
                            is_disabled=True
                        ),
                    ),
                )
            )
    await query.answer(results, is_personal=True, cache_time=30)
