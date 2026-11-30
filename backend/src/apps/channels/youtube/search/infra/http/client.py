from anyio import fail_after
from pydantic import ValidationError

from src.apps.channels.youtube.search.domain.enums.failure import SearchFailure
from src.apps.channels.youtube.search.domain.models.pages import (
    SearchCursor,
    SourcePage,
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
_REQUEST_TIMEOUT_SECONDS = 12


class YouTubeSearchGateway:
    def __init__(self, http: PublicHTTPClient) -> None:
        self.http = http

    async def first_page(self, query: str) -> SourcePage | SearchFailure:
        """Read the first anonymous YouTube search page.

        Args:
            query: Validated search phrase.
        Returns:
            Ordered media and continuation data, or a typed provider failure.
        """
        payload = await self._fetch(
            "GET",
            SearchHTTP.first_url(query),
            headers=SearchHTTP.first_headers(),
        )
        if isinstance(payload, SearchFailure):
            result: SourcePage | SearchFailure = payload
        else:
            document = SearchDocument.read(payload)
            result = (
                SearchPageMapper.first(*document)
                if document is not None
                else SearchFailure.INVALID_RESPONSE
            )
        return result

    async def next_page(
        self, cursor: SearchCursor
    ) -> SourcePage | SearchFailure:
        """Read the provider's next page using the issued continuation.

        Args:
            cursor: Opaque context obtained from an earlier search page.
        Returns:
            Ordered media and continuation data, or a typed provider failure.
        """
        payload = await self._fetch(
            "POST",
            SearchHTTP.next_url(),
            headers=SearchHTTP.next_headers(cursor),
            data=SearchHTTP.next_body(cursor),
        )
        if isinstance(payload, SearchFailure):
            result: SourcePage | SearchFailure = payload
        else:
            try:
                page = ContinuationPage.model_validate_json(payload)
            except ValidationError:
                result = SearchFailure.INVALID_RESPONSE
            else:
                result = (
                    SearchPageMapper.continuation(page)
                    or SearchFailure.INVALID_RESPONSE
                )
        return result

    async def _fetch(
        self,
        method: str,
        url: str,
        *,
        headers: dict[str, str],
        data: bytes | None = None,
    ) -> bytes | SearchFailure:
        result: bytes | SearchFailure = SearchFailure.UNAVAILABLE
        try:
            with fail_after(_REQUEST_TIMEOUT_SECONDS):
                async with self.http.request(
                    method, url, headers=headers, data=data
                ) as response:
                    if response.status == 200:
                        result = b"".join(
                            [
                                chunk
                                async for chunk in body_chunks(
                                    response, max_bytes=_MAX_RESPONSE_BYTES
                                )
                            ]
                        )
        except PublicHTTPError:
            result = SearchFailure.UNAVAILABLE
        except TimeoutError:
            result = SearchFailure.TIMEOUT
        return result
