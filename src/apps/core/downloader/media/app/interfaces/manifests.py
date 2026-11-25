from collections.abc import AsyncIterator
from contextlib import AbstractAsyncContextManager
from typing import Protocol

from src.apps.core.downloader.media.domain.results.manifests import (
    StreamManifest,
    StreamTrack,
)
from src.shared.enums.manifests import ManifestFormat


class IManifestTransfer(Protocol):
    async def inspect(
        self, url: str, *, kind: ManifestFormat, user_agent: str | None = None
    ) -> StreamManifest:
        """Read playlist variants or ordered tracks from a public manifest."""
        ...

    def open(
        self,
        track: StreamTrack,
        *,
        max_bytes: int,
        user_agent: str | None = None,
    ) -> AbstractAsyncContextManager[AsyncIterator[bytes]]:
        """Borrow one complete track in manifest order."""
        ...


class ITrackMuxer(Protocol):
    def open(
        self,
        video: AsyncIterator[bytes],
        audio: AsyncIterator[bytes],
        *,
        max_bytes: int,
    ) -> AbstractAsyncContextManager[AsyncIterator[bytes]]:
        """Copy selected MP4 streams into one file without encoding."""
        ...
