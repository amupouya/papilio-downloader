from contextlib import AbstractAsyncContextManager
from typing import Protocol

from src.shared.media.results import MediaAsset, MediaBody


class IDirectMedia(Protocol):
    def open(
        self, asset: MediaAsset
    ) -> AbstractAsyncContextManager[MediaBody]:
        """Open one original direct response."""
        ...


class IMediaStreams(Protocol):
    def open(
        self, asset: MediaAsset, *, max_height: int | None = None
    ) -> AbstractAsyncContextManager[MediaBody]:
        """Open one selected channel asset without transcoding."""
        ...
