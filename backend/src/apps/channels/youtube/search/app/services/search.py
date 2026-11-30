from src.apps.channels.youtube.search.app.interfaces.gateways import (
    IYouTubeSearchGateway,
)
from src.apps.channels.youtube.search.app.policies.pagination import (
    SearchPagination,
)
from src.apps.channels.youtube.search.domain.dtos.queries import SearchRequest
from src.apps.channels.youtube.search.domain.enums.failure import SearchFailure
from src.apps.channels.youtube.search.domain.models.pages import (
    SearchCursor,
    SearchPage,
)


class YouTubeSearchService:
    def __init__(self, gateway: IYouTubeSearchGateway) -> None:
        self.gateway = gateway

    async def search(
        self, request: SearchRequest
    ) -> SearchPage | SearchFailure:
        """Start a public search and prepare its next cursor.

        Args:
            request: The validated search phrase.
        Returns:
            Ordered results and an optional cursor, or a typed failure.
        """
        source = await self.gateway.first_page(request.query)
        return SearchPagination.page(source, previous=None)

    async def next_page(
        self, cursor: SearchCursor
    ) -> SearchPage | SearchFailure:
        """Advance one result page using an issued cursor.

        Args:
            cursor: Continuation data issued with a preceding result page.
        Returns:
            Ordered results and an optional cursor, or a typed failure.
        """
        source = await self.gateway.next_page(cursor)
        return SearchPagination.page(source, previous=cursor)
