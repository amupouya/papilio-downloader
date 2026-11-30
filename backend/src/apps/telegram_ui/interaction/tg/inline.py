from aiogram.types import InlineQuery, InlineQueryResultUnion
from dishka.integrations.aiogram import FromDishka, inject
from pydantic import ValidationError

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
from src.apps.telegram_ui.interaction.tg.inline_results import (
    InlineSearchResults,
)
from src.apps.telegram_ui.interaction.tg.presentation import SearchCard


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
        link_title = BotCopy.text(appearance, CopyKey.INLINE_LINK)
        try:
            hits = await search.find(source, text)
        except ValidationError:
            hits = ()
        if not isinstance(hits, SearchFailure):
            results = [
                InlineSearchResults.article(
                    item, index, SearchCard.labels[source], link_title
                )
                for index, item in enumerate(hits)
            ]
    await query.answer(results, is_personal=True, cache_time=30)
