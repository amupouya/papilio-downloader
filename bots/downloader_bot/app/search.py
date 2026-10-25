from collections.abc import Awaitable, Callable
from typing import Protocol

from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from downloader_contracts.search import (
    SearchQuery,
    SearchSelection,
    SearchView,
)

OfferDownload = Callable[[Message, FSMContext, str], Awaitable[None]]


class ISearchRequests(Protocol):
    async def search(self, owner: int, body: SearchQuery) -> SearchView: ...
    async def search_page(
        self, owner: int, id: str, offset: int
    ) -> SearchView: ...
    async def search_selection(
        self, owner: int, id: str, index: int
    ) -> SearchSelection: ...
