from typing import Protocol

from src.apps.channels.soundcloud.search.domain.results.pages import (
    SearchCursor,
)
from src.shared.media.search import MediaSearchPage


class ISoundCloudSearchGateway(Protocol):
    async def first_page(
        self, query: str
    ) -> MediaSearchPage[SearchCursor]: ...

    async def next_page(
        self, cursor: SearchCursor
    ) -> MediaSearchPage[SearchCursor]: ...
