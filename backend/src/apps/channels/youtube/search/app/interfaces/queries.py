from typing import Protocol

from src.apps.channels.youtube.search.domain.dtos.queries import SearchRequest
from src.apps.channels.youtube.search.domain.results.pages import (
    SearchCursor,
    SearchFailure,
    SearchPage,
)


class IYouTubeSearch(Protocol):
    async def search(
        self, request: SearchRequest
    ) -> SearchPage | SearchFailure:
        """Read the first provider page of video and Shorts metadata."""
        ...

    async def next_page(
        self, cursor: SearchCursor
    ) -> SearchPage | SearchFailure:
        """Continue from the opaque cursor on a previous result page."""
        ...
