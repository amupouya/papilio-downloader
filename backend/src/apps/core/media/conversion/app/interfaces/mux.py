from collections.abc import AsyncIterator
from contextlib import AbstractAsyncContextManager
from typing import Protocol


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
