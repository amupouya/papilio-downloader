from typing import Protocol

from src.apps.channels.soundcloud.search.domain.results.pages import (
    SearchCursor,
)
from src.shared.media.search import MediaSearchPage, MediaSearchRequest


class ISoundCloudSearch(Protocol):
    async def search(
        self, request: MediaSearchRequest
    ) -> MediaSearchPage[SearchCursor]: ...

    async def next_page(
        self, cursor: SearchCursor
    ) -> MediaSearchPage[SearchCursor]: ...
