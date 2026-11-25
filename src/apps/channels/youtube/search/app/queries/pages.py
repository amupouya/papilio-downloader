from src.apps.channels.youtube.search.app.interfaces.gateways import (
    IYouTubeSearchGateway,
)
from src.apps.channels.youtube.search.domain.dtos.queries import SearchRequest
from src.apps.channels.youtube.search.domain.errors import YouTubeSearchError
from src.apps.channels.youtube.search.domain.results.pages import (
    SearchCursor,
    SearchPage,
    SourcePage,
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
        return self._page(source, previous=None)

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
        return self._page(source, previous=cursor)

    @staticmethod
    def _page(
        source: SourcePage, *, previous: SearchCursor | None
    ) -> SearchPage:
        token = source.continuation
        if token is None:
            return SearchPage(items=source.items, next_cursor=None)
        if previous is not None and token == previous.token:
            raise YouTubeSearchError("repeated_search_cursor")
        version = (
            previous.client_version if previous else source.client_version
        )
        if version is None:
            raise YouTubeSearchError("invalid_search_response")
        visitor_data = source.visitor_data
        if visitor_data is None and previous is not None:
            visitor_data = previous.visitor_data
        cursor = SearchCursor(
            token=token, client_version=version, visitor_data=visitor_data
        )
        return SearchPage(items=source.items, next_cursor=cursor)
