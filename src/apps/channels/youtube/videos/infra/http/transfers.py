from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from src.apps.channels.youtube.videos.domain.errors import VideoDownloadError
from src.apps.channels.youtube.videos.domain.results.downloads import (
    VideoDownload,
    VideoSource,
)
from src.shared.infra.http.client import PublicHTTPClient
from src.shared.infra.http.errors import HTTPFailure, PublicHTTPError
from src.shared.infra.http.media import HTML_TYPES
from src.shared.infra.http.streams import body_chunks


class VideoTransfer:
    def __init__(self, http: PublicHTTPClient) -> None:
        self.http = http

    @asynccontextmanager
    async def open(
        self, source: VideoSource, *, max_bytes: int
    ) -> AsyncGenerator[VideoDownload]:
        """Read the full CDN response without altering its bytes.

        Args:
            source: A validated ready video from the catalogue.
            max_bytes: Maximum actual file size in bytes.
        Yields:
            The native file body until the response context exits.
        Raises:
            PublicHTTPError: The response or its body failed validation.
            VideoDownloadError: The returned file differs from the selection.
        """
        async with self.http.open(
            source.url, follow_redirects=True, user_agent=source.user_agent
        ) as response:
            if response.status != 200:
                raise PublicHTTPError(
                    HTTPFailure.HTTP_ERROR, status=response.status
                )
            if response.content_type in HTML_TYPES:
                raise VideoDownloadError("unexpected_video_response")
            size = source.size_bytes
            if size is not None and response.content_length not in {
                None,
                size,
            }:
                raise VideoDownloadError("incomplete_video_response")
            bound = min(max_bytes, size) if size is not None else max_bytes
            chunks = body_chunks(response, max_bytes=bound)
            if size is not None and response.content_length is None:
                chunks = self._complete(chunks, size)
            yield VideoDownload(
                source.video, size or response.content_length, chunks
            )

    @staticmethod
    async def _complete(
        body: AsyncGenerator[bytes], expected: int
    ) -> AsyncGenerator[bytes]:
        received = 0
        async for chunk in body:
            received += len(chunk)
            yield chunk
        if received != expected:
            raise VideoDownloadError("incomplete_video_response")
