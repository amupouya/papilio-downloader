from json import dumps

from pydantic import ValidationError
from yarl import URL

from src.apps.channels.pinterest.search.domain.results.pages import (
    SearchCursor,
)
from src.apps.channels.pinterest.search.infra.http.mappers import (
    PinterestPageMapper,
)
from src.apps.channels.pinterest.search.infra.http.schemas import PinterestPage
from src.shared.infra.http.catalogues import CatalogueHTTP
from src.shared.media.errors import MediaSourceError
from src.shared.media.search import MediaSearchPage

_ORIGIN = URL("https://www.pinterest.com")


class PinterestSearchGateway:
    def __init__(self, http: CatalogueHTTP) -> None:
        self.http = http

    async def first_page(self, query: str) -> MediaSearchPage[SearchCursor]:
        result = await self._page(query, bookmark=None)
        return result

    async def next_page(
        self, cursor: SearchCursor
    ) -> MediaSearchPage[SearchCursor]:
        result = await self._page(cursor.query, bookmark=cursor.bookmark)
        return result

    async def _page(
        self, query: str, *, bookmark: str | None
    ) -> MediaSearchPage[SearchCursor]:
        source = URL("/search/pins/").with_query(q=query)
        options = {"query": query, "scope": "pins", "rs": "typed"}
        parameters = {"options": options, "context": {}}
        if bookmark is not None:
            parameters["options"] = {**options, "bookmarks": [bookmark]}
        url = (_ORIGIN / "resource/BaseSearchResource/get/").with_query(
            source_url=str(source), data=dumps(parameters)
        )
        data = await self.http.object(
            str(url),
            headers={
                "Accept": "application/json",
                "X-Requested-With": "XMLHttpRequest",
                "X-Pinterest-PWS-Handler": "www/search/[scope].js",
                "Referer": str(_ORIGIN) + str(source),
            },
        )
        try:
            page = PinterestPage.model_validate(data)
            return PinterestPageMapper.page(page, query)
        except (ValidationError, ValueError):
            raise MediaSourceError("invalid_pinterest_search_page") from None
