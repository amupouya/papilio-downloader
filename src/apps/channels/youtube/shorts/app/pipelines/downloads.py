from contextlib import AbstractAsyncContextManager

from src.apps.channels.youtube.videos.app.interfaces.downloads import (
    IYouTubeVideos,
)
from src.apps.channels.youtube.videos.domain.dtos.downloads import VideoRequest
from src.apps.channels.youtube.videos.domain.enums.pages import VideoPage
from src.apps.channels.youtube.videos.domain.results.downloads import (
    VideoDownload,
)


class ShortDownloads:
    def __init__(self, videos: IYouTubeVideos) -> None:
        self.videos = videos

    def open(
        self, request: VideoRequest
    ) -> AbstractAsyncContextManager[VideoDownload]:
        """Open the ready file associated with the canonical Shorts page.

        Args:
            request: YouTube Short identity and maximum height in pixels.
        Returns:
            The bounded file stream and selected metadata context.
        """
        return self.videos.open(request, page=VideoPage.SHORTS)
