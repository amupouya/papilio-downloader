from pydantic import ValidationError
from yarl import URL

from src.apps.channels.soundcloud.search.domain.results.pages import (
    SearchCursor,
)
from src.apps.channels.soundcloud.search.infra.http.mappers import (
    SoundCloudPageMapper,
)
from src.apps.channels.soundcloud.search.infra.http.schemas import (
    SoundCloudPage,
)
from src.shared.infra.http.catalogues import CatalogueHTTP
from src.shared.infra.soundcloud.identity import SoundCloudIdentity
from src.shared.media.errors import MediaSourceError
from src.shared.media.search import MediaSearchPage

_API = URL("https://api-v2.soundcloud.com/search/tracks")


class SoundCloudSearchGateway:
    def __init__(
        self, http: CatalogueHTTP, identity: SoundCloudIdentity
    ) -> None:
        self.http = http
        self.identity = identity

    async def first_page(self, query: str) -> MediaSearchPage[SearchCursor]:
        client_id = await self.identity.public_id()
        url = _API.with_query(q=query, limit=20, linked_partitioning=1)
        result = await self._page(url, client_id)
        return result

    async def next_page(
        self, cursor: SearchCursor
    ) -> MediaSearchPage[SearchCursor]:
        url = URL(cursor.url)
        if (
            url.scheme != _API.scheme
            or url.host != _API.host
            or url.path != _API.path
            or url.user is not None
            or url.port != _API.port
        ):
            raise MediaSourceError("unsafe_search_cursor")
        result = await self._page(url, cursor.client_id)
        return result

    async def _page(
        self, url: URL, client_id: str
    ) -> MediaSearchPage[SearchCursor]:
        data = await self.http.object(
            str(url.update_query(client_id=client_id))
        )
        try:
            page = SoundCloudPage.model_validate(data)
            return SoundCloudPageMapper.page(page, client_id)
        except (ValidationError, ValueError):
            raise MediaSourceError("invalid_soundcloud_search_page") from None
