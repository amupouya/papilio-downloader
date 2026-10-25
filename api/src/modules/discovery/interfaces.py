from datetime import datetime
from typing import Protocol

from downloader_contracts.search import (
    SearchQuery,
    SearchSelection,
    SearchView,
)
from src.modules.discovery.domain.models import SearchPageModel


class SearchPages(Protocol):
    async def cached(
        self, owner: int, key: str, now: datetime
    ) -> SearchPageModel | None: ...
    async def get(
        self, owner: int, id: str, now: datetime
    ) -> SearchPageModel | None: ...
    async def child(
        self, owner: int, previous: str
    ) -> SearchPageModel | None: ...
    async def save(self, page: SearchPageModel) -> SearchPageModel: ...
    async def prune(self, before: datetime) -> None: ...


class IDiscovery(Protocol):
    async def start(self, owner: int, query: SearchQuery) -> SearchView: ...
    async def page(self, owner: int, id: str, offset: int) -> SearchView: ...
    async def select(
        self, owner: int, id: str, index: int
    ) -> SearchSelection: ...
