from contextlib import AbstractAsyncContextManager
from typing import Protocol

from src.apps.channels.youtube.videos.domain.dtos.downloads import VideoRequest
from src.apps.channels.youtube.videos.domain.results.downloads import (
    VideoDownload,
)


class IYouTubeShorts(Protocol):
    def open(
        self, request: VideoRequest
    ) -> AbstractAsyncContextManager[VideoDownload]:
        """Open the original file selected for a YouTube Short."""
        ...
