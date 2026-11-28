from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from papilio.core.config import StorageConfig

from src.shared.enums.media import MediaKind
from src.shared.infra.http.client import PublicHTTPClient
from src.shared.infra.http.streams import body_chunks
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaAsset, MediaBody

_PREFIXES = {
    MediaKind.PHOTO: "image/",
    MediaKind.VIDEO: "video/",
    MediaKind.AUDIO: "audio/",
}


class MediaTransfer:
    def __init__(self, http: PublicHTTPClient, storage: StorageConfig) -> None:
        self.http = http
        self.storage = storage

    @asynccontextmanager
    async def open(self, asset: MediaAsset) -> AsyncGenerator[MediaBody]:
        """Borrow original bytes of an already resolved direct source."""
        if asset.manifest is not None:
            raise MediaSourceError("manifest_transfer_required")
        limit = self.storage.max_file_size
        if asset.size_bytes is not None:
            limit = min(limit, asset.size_bytes)
        # Source headers belong to the selected URL and stay on that hop.
        source = (
            self.http.request(
                "GET", asset.url, headers=dict(asset.request_headers)
            )
            if asset.request_headers
            else self.http.open(
                asset.url, follow_redirects=True, user_agent=asset.user_agent
            )
        )
        async with source as response:
            if response.status != 200:
                raise MediaSourceError(f"media_http_{response.status}")
            if (
                response.content_type != "application/octet-stream"
                and not response.content_type.startswith(_PREFIXES[asset.kind])
            ):
                raise MediaSourceError("unexpected_media_type")
            size = response.content_length
            expected = asset.size_bytes
            if expected is not None and size not in {None, expected}:
                raise MediaSourceError("incomplete_media")
            chunks = body_chunks(response, max_bytes=limit)
            if size is None and expected is not None:
                chunks = self._complete(chunks, expected)
            yield MediaBody(expected or size, chunks)

    @staticmethod
    async def _complete(
        body: AsyncGenerator[bytes], expected: int
    ) -> AsyncGenerator[bytes]:
        received = 0
        async for chunk in body:
            received += len(chunk)
            yield chunk
        if received != expected:
            raise MediaSourceError("incomplete_media")
