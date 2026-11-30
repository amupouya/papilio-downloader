from unittest.mock import Mock, call

import pytest
from dishka import Provider, Scope
from pydantic import SecretStr

from src.apps.channels.youtube.playlists.app.interfaces.catalogues import (
    IYouTubePlaylists,
)
from src.apps.channels.youtube.playlists.domain.results.members import (
    PlaylistMember,
    PlaylistMembers,
)
from src.apps.channels.youtube.videos.app.interfaces.downloads import (
    IVideoCatalogue,
)
from src.apps.channels.youtube.videos.domain.dtos.downloads import VideoRequest
from src.apps.channels.youtube.videos.domain.enums.pages import VideoPage
from src.apps.channels.youtube.videos.domain.errors import VideoDownloadError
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
from src.apps.core.downloader.links.app.interfaces.links import (
    ILinkInspectionService,
)
from src.bootstrap.api import create_api_app
from src.settings.config import DownloaderSettings
from src.shared.enums.media import MediaKind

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
        links = await container.get(ILinkInspectionService)
        preparation = await container.get(IDownloadPreparation)
        selected = [
            item async for item in preparation.prepare(links.resolve(url))
        ]

    sessions.read.assert_awaited_once()
    videos.select.assert_awaited_once_with(
        VideoRequest(video_id="abcdefghijk"),
        page=page,
        max_bytes=settings.storage.max_file_size,
        session=sessions.read.return_value,
    )
    (selection,) = selected
    assert selection.kind == "asset"
    asset = selection.asset
    assert asset.kind is MediaKind.VIDEO
    assert asset.extension == "mp4"
    assert asset.url == "https://videos.googlevideo.com/original"
    assert asset.size_bytes == 123
    assert asset.user_agent == "test-agent"


async def test_playlist_keeps_order_when_an_entry_is_unavailable(
    settings: DownloaderSettings,
) -> None:
    videos = Mock(spec=IVideoCatalogue)
    videos.select.side_effect = [
        VideoSource(
            VideoDetails("abcdefghijk", "First", 1080, 20.0),
            "https://videos.googlevideo.com/first",
            123,
            "test-agent",
        ),
        VideoDownloadError("no_selected_format"),
        VideoSource(
            VideoDetails("lmnopqrstuv", "Last", 1080, 20.0),
            "https://videos.googlevideo.com/last",
            123,
            "test-agent",
        ),
    ]
    playlists = Mock(spec=IYouTubePlaylists)
    playlists.videos.return_value = PlaylistMembers(
        (
            PlaylistMember("abcdefghijk"),
            PlaylistMember(None),
            PlaylistMember("ABCDEFGHIJK"),
            PlaylistMember("lmnopqrstuv", is_short=True),
        ),
        has_more=True,
    )
    sessions = Mock(spec=IYouTubeSession)
    sessions.read.return_value = None
    provider = Provider(scope=Scope.APP)
    provider.provide(lambda: videos, provides=IVideoCatalogue, override=True)
    provider.provide(lambda: sessions, provides=IYouTubeSession, override=True)
    provider.provide(
        lambda: playlists, provides=IYouTubePlaylists, override=True
    )
    app = create_api_app(settings, providers=(provider,))
    async with app.router.lifespan_context(app):
        container = app.state.dishka_container
        links = await container.get(ILinkInspectionService)
        preparation = await container.get(IDownloadPreparation)
        link = links.resolve("https://youtu.be/abcdefghijk?list=RDabcdefghijk")
        selected = [item async for item in preparation.prepare(link)]

    playlists.videos.assert_awaited_once_with(
        "RDabcdefghijk", seed="abcdefghijk", session=None
    )
    sessions.read.assert_awaited_once()
    assert videos.select.await_args_list == [
        call(
            VideoRequest(video_id=video_id),
            page=page,
            max_bytes=settings.storage.max_file_size,
            session=None,
        )
        for video_id, page in (
            ("abcdefghijk", VideoPage.WATCH),
            ("ABCDEFGHIJK", VideoPage.WATCH),
            ("lmnopqrstuv", VideoPage.SHORTS),
        )
    ]
    assert [
        item.asset.title if item.kind == "asset" else item.reason
        for item in selected
        if item.kind != "borrowed"
    ] == [
        "First",
        "youtube_playlist_item_unavailable",
        "no_selected_format",
        "Last",
        "youtube_mix_has_more",
    ]
