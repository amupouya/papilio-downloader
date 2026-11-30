from typing import Protocol

from src.apps.telegram_ui.interaction.domain.appearance import BotAppearance
from src.apps.telegram_ui.interaction.domain.home import Home
from src.apps.telegram_ui.interaction.domain.search import (
    SearchFailure,
    SearchResult,
    SearchSource,
)


class ITelegramHome(Protocol):
    async def read(
        self,
        bot_id: int,
        language_code: str | None = None,
        *,
        telegram_user_id: int | None = None,
    ) -> Home: ...

    async def appearance(
        self,
        bot_id: int,
        language_code: str | None = None,
        *,
        telegram_user_id: int | None = None,
    ) -> BotAppearance: ...


class ITelegramSearch(Protocol):
    async def find(
        self, source: SearchSource, text: str
    ) -> tuple[SearchResult, ...] | SearchFailure: ...
