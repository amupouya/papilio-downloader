from typing import Protocol

from src.apps.telegram_ui.interaction.domain.enums.search import (
    SearchFailure,
    SearchSource,
)
from src.apps.telegram_ui.interaction.domain.models.appearance import (
    BotAppearance,
)
from src.apps.telegram_ui.interaction.domain.models.home import Home
from src.apps.telegram_ui.interaction.domain.models.search import SearchResult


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
