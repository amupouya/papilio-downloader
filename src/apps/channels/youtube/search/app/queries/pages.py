from src.apps.channels.youtube.search.app.interfaces.gateways import (
    IYouTubeSearchGateway,
)
from src.apps.channels.youtube.search.app.mappers.pages import search_page
from src.apps.channels.youtube.search.domain.dtos.queries import SearchRequest
from src.apps.channels.youtube.search.domain.results.pages import (
    SearchCursor,
    SearchPage,
)


class YouTubeSearch:
    def __init__(self, gateway: IYouTubeSearchGateway) -> None:
        self.gateway = gateway

    async def search(self, request: SearchRequest) -> SearchPage:
        """Start a public search and prepare its next cursor.

        Args:
            request: The validated search phrase.
        Returns:
            Ordered results and an optional continuation cursor.
        Raises:
            YouTubeSearchError: The page has unusable continuation data.
        """
        source = await self.gateway.first_page(request.query)
        return search_page(source, previous=None)

    async def next_page(self, cursor: SearchCursor) -> SearchPage:
        """Advance one result page using an issued cursor.

        Args:
            cursor: Continuation data issued with a preceding result page.
        Returns:
            Ordered results and the new cursor, if the search can advance.
        Raises:
            YouTubeSearchError: The provider repeats the cursor or fails.
        """
        source = await self.gateway.next_page(cursor)
        return search_page(source, previous=cursor)
