from collections.abc import AsyncIterator
from contextlib import AbstractAsyncContextManager
from typing import Protocol

from src.apps.channels.ph.streams.domain.results.manifests import (
    StreamManifest,
    StreamTrack,
)
from src.shared.enums.manifests import ManifestFormat


class IManifestTransfer(Protocol):
    async def inspect(
        self, url: str, *, kind: ManifestFormat
    ) -> StreamManifest:
        """Read playlist variants or ordered tracks from a public manifest."""
        ...

    def open(
        self, track: StreamTrack, *, max_bytes: int
    ) -> AbstractAsyncContextManager[AsyncIterator[bytes]]:
        """Borrow one complete track in manifest order."""
        ...
