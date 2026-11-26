from contextlib import AbstractAsyncContextManager
from typing import Protocol

from pydantic import SecretStr

from src.apps.channels.youtube.videos.domain.dtos.downloads import VideoRequest
from src.apps.channels.youtube.videos.domain.results.downloads import (
    VideoDownload,
)


class IYouTubeShorts(Protocol):
    def open_short(
        self, request: VideoRequest, *, session: SecretStr | None = None
    ) -> AbstractAsyncContextManager[VideoDownload]:
        """Open the original file selected for a YouTube Short."""
        ...
