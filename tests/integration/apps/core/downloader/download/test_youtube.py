from unittest.mock import Mock

import pytest
from dishka import Provider, Scope
from pydantic import SecretStr

from src.apps.channels.youtube.videos.app.interfaces.downloads import (
    IVideoCatalogue,
)
from src.apps.channels.youtube.videos.domain.dtos.downloads import VideoRequest
from src.apps.channels.youtube.videos.domain.enums.pages import VideoPage
from src.apps.channels.youtube.videos.domain.results.downloads import (
    VideoDetails,
    VideoSource,
)
from src.apps.core.downloader.credentials.app.interfaces.cookies import (
    IYouTubeSession,
)
from src.apps.core.downloader.download.app.interfaces.preparation import (
    IDownloadPreparation,
)
from src.apps.core.downloader.links.app.interfaces.queries import ILinkQueries
from src.bootstrap.api import create_api_app
from src.settings.config import DownloaderSettings
from src.shared.enums.media import MediaKind
from src.shared.media.results import MediaAsset

pytestmark = pytest.mark.integration


@pytest.mark.parametrize(
    ("url", "page"),
    [
        ("https://youtu.be/abcdefghijk", VideoPage.WATCH),
        ("https://www.youtube.com/shorts/abcdefghijk", VideoPage.SHORTS),
    ],
)
async def test_youtube_prepares_original_ready_mp4(
    settings: DownloaderSettings, url: str, page: VideoPage
) -> None:
    videos = Mock(spec=IVideoCatalogue)
    videos.select.return_value = VideoSource(
        VideoDetails("abcdefghijk", "Title", 1080, 78.0),
        "https://videos.googlevideo.com/original",
        123,
        "test-agent",
    )
    sessions = Mock(spec=IYouTubeSession)
    sessions.read.return_value = SecretStr("isolated-cookie")
    provider = Provider(scope=Scope.APP)
    provider.provide(lambda: videos, provides=IVideoCatalogue, override=True)
    provider.provide(lambda: sessions, provides=IYouTubeSession, override=True)
    app = create_api_app(settings, providers=(provider,))
    async with app.router.lifespan_context(app):
        container = app.state.dishka_container
        links = await container.get(ILinkQueries)
        preparation = await container.get(IDownloadPreparation)
        selected = [
            item async for item in preparation.prepare(links.resolve(url))
        ]

    sessions.read.assert_awaited_once()
    videos.select.assert_awaited_once_with(
        VideoRequest(video_id="abcdefghijk", max_height=4320),
        page=page,
        max_bytes=settings.storage.max_file_size,
        session=sessions.read.return_value,
    )
    (asset,) = selected
    assert isinstance(asset, MediaAsset)
    assert asset.kind is MediaKind.VIDEO
    assert asset.extension == "mp4"
    assert asset.url == "https://videos.googlevideo.com/original"
    assert asset.size_bytes == 123
    assert asset.user_agent == "test-agent"
