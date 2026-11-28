from typing import Protocol

from src.apps.telegram_ui.interaction.domain.home import Home
from src.apps.telegram_ui.interaction.domain.search import (
    SearchFailure,
    SearchResult,
    SearchSource,
)


class ITelegramHome(Protocol):
    async def read(self, bot_id: int) -> Home: ...


class ITelegramSearch(Protocol):
    async def find(
        self, source: SearchSource, text: str
    ) -> tuple[SearchResult, ...] | SearchFailure: ...
