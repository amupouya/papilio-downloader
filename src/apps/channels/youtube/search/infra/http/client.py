from anyio import fail_after
from pydantic import ValidationError

from src.apps.channels.youtube.search.domain.dtos.queries import SearchRequest
from src.apps.channels.youtube.search.domain.errors import YouTubeSearchError
from src.apps.channels.youtube.search.domain.results.pages import (
    SearchCursor,
    SearchPage,
)
from src.apps.channels.youtube.search.infra.http.documents import (
    SearchDocument,
)
from src.apps.channels.youtube.search.infra.http.mappers import (
    SearchPageMapper,
)
from src.apps.channels.youtube.search.infra.http.requests import SearchHTTP
from src.apps.channels.youtube.search.infra.http.schemas import (
    ContinuationPage,
)
from src.shared.infra.http.client import PublicHTTPClient
from src.shared.infra.http.errors import PublicHTTPError
from src.shared.infra.http.streams import body_chunks

_MAX_RESPONSE_BYTES = 4 * 1024 * 1024


class YouTubeSearch:
    def __init__(self, http: PublicHTTPClient) -> None:
        self.http = http

    async def search(self, request: SearchRequest) -> SearchPage:
        """Read the first anonymous YouTube search page.

        Args:
            request: Validated search phrase.
        Returns:
            Ordered media metadata and an optional continuation.
        Raises:
            YouTubeSearchError: The upstream page could not be used.
        """
        payload = await self._fetch(
            "GET",
            SearchHTTP.first_url(request.query),
            headers=SearchHTTP.first_headers(),
        )
        page, config = SearchDocument.read(payload)
        return SearchPageMapper.first(page, config)

    async def next_page(self, cursor: SearchCursor) -> SearchPage:
        """Read the provider's next page using the issued continuation.

        Args:
            cursor: Opaque context obtained from an earlier search page.
        Returns:
            Ordered media metadata and an optional new continuation.
        Raises:
            YouTubeSearchError: The continuation or response could not be used.
        """
        payload = await self._fetch(
            "POST",
            SearchHTTP.next_url(),
            headers=SearchHTTP.next_headers(cursor),
            data=SearchHTTP.next_body(cursor),
        )
        try:
            page = ContinuationPage.model_validate_json(payload)
        except ValidationError:
            raise YouTubeSearchError("invalid_search_response") from None
        return SearchPageMapper.next(page, cursor)

    async def _fetch(
        self,
        method: str,
        url: str,
        *,
        headers: dict[str, str],
        data: bytes | None = None,
    ) -> bytes:
        try:
            with fail_after(12):
                async with self.http.request(
                    method, url, headers=headers, data=data
                ) as response:
                    if response.status != 200:
                        raise YouTubeSearchError(
                            f"search_http_{response.status}"
                        )
                    return b"".join(
                        [
                            chunk
                            async for chunk in body_chunks(
                                response, max_bytes=_MAX_RESPONSE_BYTES
                            )
                        ]
                    )
        except PublicHTTPError as error:
            raise YouTubeSearchError(error.code.value) from None
        except TimeoutError:
            raise YouTubeSearchError("search_timeout") from None
