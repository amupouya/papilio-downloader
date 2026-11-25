from contextlib import AbstractAsyncContextManager
from typing import Protocol

from pydantic import SecretStr

from src.apps.channels.youtube.videos.domain.dtos.downloads import VideoRequest
from src.apps.channels.youtube.videos.domain.enums.pages import VideoPage
from src.apps.channels.youtube.videos.domain.results.downloads import (
    VideoDownload,
    VideoSource,
)


class IVideoCatalogue(Protocol):
    async def select(
        self,
        request: VideoRequest,
        *,
        max_bytes: int,
        page: VideoPage = VideoPage.WATCH,
        session: SecretStr | None = None,
    ) -> VideoSource:
        """Select one ready source matching the quality and size limits."""
        ...


class IVideoTransfer(Protocol):
    def open(
        self, source: VideoSource, *, max_bytes: int
    ) -> AbstractAsyncContextManager[VideoDownload]:
        """Borrow the original source body as a bounded stream."""
        ...


class IYouTubeVideos(Protocol):
    def open(
        self,
        request: VideoRequest,
        *,
        page: VideoPage = VideoPage.WATCH,
        session: SecretStr | None = None,
    ) -> AbstractAsyncContextManager[VideoDownload]:
        """Select a ready YouTube video and open its original file stream."""
        ...
