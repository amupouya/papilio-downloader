from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from src.apps.channels.ph.files.domain.results.sources import (
    FileSource,
    SourceRedirect,
)
from src.apps.channels.ph.files.infra.http.responses import HTTPFileResponse
from src.shared.infra.http.client import REDIRECT_STATUSES, PublicHTTPClient


class HTTPFileSource:
    def __init__(self, http: PublicHTTPClient) -> None:
        self.http = http

    @asynccontextmanager
    async def open(
        self, url: str, *, max_bytes: int
    ) -> AsyncGenerator[FileSource]:
        """Open a file source and borrow its original bytes for this context.

        Args:
            url: Absolute HTTP(S) input URL.
            max_bytes: Upper bound for file bytes.
        Yields:
            A file stream or the response's handoff for another operation.
        Raises:
            PublicHTTPError: The destination, response, or read failed.
            ValueError: The byte bound is not positive.
        """
        if max_bytes < 1:
            raise ValueError("max_bytes must be positive")
        async with self.http.open(url) as response:
            if response.status in REDIRECT_STATUSES:
                yield SourceRedirect(url=str(self.http.redirect(response)))
                return
            yield HTTPFileResponse.source(response, max_bytes)
