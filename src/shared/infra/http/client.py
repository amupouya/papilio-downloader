from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from aiohttp import ClientError, ClientResponse, ClientSession
from yarl import URL

from src.shared.infra.http.errors import HTTPFailure, PublicHTTPError
from src.shared.infra.http.network import PublicURL

REDIRECT_STATUSES = frozenset({301, 302, 303, 307, 308})


class PublicHTTPClient:
    def __init__(self, session: ClientSession, urls: PublicURL) -> None:
        self.session = session
        self.urls = urls

    @asynccontextmanager
    async def open(
        self,
        url: str,
        *,
        follow_redirects: bool = False,
        byte_range: str | None = None,
    ) -> AsyncGenerator[ClientResponse]:
        """Open a public response, checking every requested destination.

        Args:
            url: Absolute HTTP(S) input.
            follow_redirects: Follow up to five validated hops when requested.
            byte_range: Optional HTTP Range header for a media segment.
        Yields:
            One response for the duration of this context.
        Raises:
            PublicHTTPError: Invalid destination, HTTP connection, or redirect.
        """
        target = self.urls.parse(url)
        headers = {"Range": byte_range} if byte_range else None
        for _ in range(6):
            try:
                response = await self.session.get(
                    target, allow_redirects=False, headers=headers
                )
            except (ClientError, TimeoutError):
                raise PublicHTTPError(HTTPFailure.TRANSFER_FAILED) from None
            async with response:
                if (
                    not follow_redirects
                    or response.status not in REDIRECT_STATUSES
                ):
                    yield response
                    return
                target = self.redirect(response)
        raise PublicHTTPError(HTTPFailure.INVALID_REDIRECT)

    def redirect(self, response: ClientResponse) -> URL:
        """Resolve one validated Location header from a borrowed response."""
        return self.urls.redirect(
            response.url, response.headers.get("Location")
        )
