from typing import Protocol

from src.apps.channels.youtube.search.domain.enums.failure import SearchFailure
from src.apps.channels.youtube.search.domain.models.pages import (
    SearchCursor,
    SourcePage,
)


class IYouTubeSearchGateway(Protocol):
    async def first_page(self, query: str) -> SourcePage | SearchFailure:
        """Read the provider's initial results and continuation data."""
        ...

    async def next_page(
        self, cursor: SearchCursor
    ) -> SourcePage | SearchFailure:
        """Read the next provider response using the supplied cursor."""
        ...
