from typing import Protocol

from src.apps.channels.youtube.search.domain.results.pages import (
    SearchCursor,
    SourcePage,
)


class IYouTubeSearchGateway(Protocol):
    async def first_page(self, query: str) -> SourcePage:
        """Read the provider's initial results and continuation data."""
        ...

    async def next_page(self, cursor: SearchCursor) -> SourcePage:
        """Read the next provider response using the supplied cursor."""
        ...
