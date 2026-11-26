from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import pytest
from dishka import Provider, Scope, provide
from pydantic import SecretStr

from src.apps.channels.youtube.videos.app.interfaces.downloads import (
    IVideoTransfer,
    IYouTubeVideos,
)
from src.apps.channels.youtube.videos.app.interfaces.shorts import (
    IYouTubeShorts,
)
from src.apps.channels.youtube.videos.domain.dtos.downloads import VideoRequest
from src.apps.channels.youtube.videos.domain.results.downloads import (
    VideoDownload,
    VideoSource,
)
from src.bootstrap.api import create_api_app
from src.settings.config import DownloaderSettings
from src.shared.infra.ytdlp.client import YTDLP
from src.shared.infra.ytdlp.schemas import ExtractionRequest

pytestmark = pytest.mark.integration
_VIDEO_ID = "abcdefghijk"
_MEDIA = b"original MP4 bytes"
_SOURCE = "https://rr1.googlevideo.com/videoplayback?sig=a%2Bb"


class CatalogueFixture(YTDLP):
    def __init__(self) -> None:
        self.requests: list[ExtractionRequest] = []

    async def extract(self, request: ExtractionRequest) -> dict[str, object]:
        self.requests.append(request)
        return {
            "id": _VIDEO_ID,
            "title": "One short",
            "height": 640,
            "duration": 12,
            "url": _SOURCE,
            "ext": "mp4",
            "protocol": "https",
            "vcodec": "avc1.42001E",
            "acodec": "mp4a.40.2",
            "filesize": len(_MEDIA),
        }


class TransferFixture:
    @asynccontextmanager
    async def open(
        self, source: VideoSource, *, max_bytes: int
    ) -> AsyncGenerator[VideoDownload]:
        assert source.url == _SOURCE
        assert source.size_bytes == len(_MEDIA) <= max_bytes

        async def chunks() -> AsyncGenerator[bytes]:
            yield _MEDIA

        yield VideoDownload(source.video, source.size_bytes, chunks())


class YouTubeFixtureProvider(Provider):
    scope = Scope.APP

    catalogue = provide(CatalogueFixture, provides=YTDLP, override=True)
    transfer = provide(TransferFixture, provides=IVideoTransfer, override=True)


async def test_shorts_and_watch_select_their_page_and_share_the_file_pipeline(
    settings: DownloaderSettings,
) -> None:
    app = create_api_app(settings, providers=(YouTubeFixtureProvider(),))
    request = VideoRequest(video_id=_VIDEO_ID, max_height=720)
    async with app.router.lifespan_context(app):
        container = app.state.dishka_container
        shorts = await container.get(IYouTubeShorts)
        watch = await container.get(IYouTubeVideos)
        cookie = SecretStr("example session")
        for stream in (
            shorts.open_short(request, session=cookie),
            watch.open(request),
        ):
            async with stream as result:
                assert result.video.id == _VIDEO_ID
                assert result.video.height == 640
                assert (
                    b"".join([chunk async for chunk in result.chunks])
                    == _MEDIA
                )
        extractor = await container.get(YTDLP)
        assert isinstance(extractor, CatalogueFixture)
        short, video = extractor.requests
        assert short.url == f"https://www.youtube.com/shorts/{_VIDEO_ID}"
        assert video.url == f"https://www.youtube.com/watch?v={_VIDEO_ID}"
        assert short.youtube_session is cookie
        assert video.youtube_session is None
        assert short.format == video.format
        assert "[height<=720]" in short.format
        assert f"[filesize<=?{settings.storage.max_file_size}]" in short.format
