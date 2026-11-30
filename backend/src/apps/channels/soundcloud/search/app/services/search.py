from src.apps.channels.soundcloud.search.app.interfaces.gateway import (
    ISoundCloudSearchGateway,
)
from src.apps.channels.soundcloud.search.domain.results.pages import (
    SearchCursor,
)
from src.shared.media.errors import MediaSourceError
from src.shared.media.search import MediaSearchPage, MediaSearchRequest


class SoundCloudSearchService:
    def __init__(self, gateway: ISoundCloudSearchGateway) -> None:
        self.gateway = gateway

    async def search(
        self, request: MediaSearchRequest
    ) -> MediaSearchPage[SearchCursor]:
        """Read the first source search page."""
        result = await self.gateway.first_page(request.query)
        return result

    async def next_page(
        self, cursor: SearchCursor
    ) -> MediaSearchPage[SearchCursor]:
        """Read a continuation and reject a repeated cursor."""
        page = await self.gateway.next_page(cursor)
        if page.next_cursor == cursor:
            raise MediaSourceError("repeated_search_cursor")
        return page
