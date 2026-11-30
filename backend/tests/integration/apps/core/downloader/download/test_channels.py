from unittest.mock import Mock

import pytest
from dishka import Provider, Scope

from src.apps.channels.pinterest.pins.app.interfaces.reads import (
    IPinterestPins,
)
from src.apps.channels.radiojavan.catalogue.app.interfaces.reads import (
    IRadioJavanRecordings,
)
from src.apps.channels.radiojavan.playlists.app.interfaces.reads import (
    IRadioJavanPlaylists,
)
from src.apps.channels.radiojavan.shares.app.interfaces.reads import (
    IRadioJavanShares,
)
from src.apps.channels.soundcloud.sets.app.interfaces.reads import (
    ISoundCloudSets,
)
from src.apps.channels.soundcloud.shares.app.interfaces.reads import (
    ISoundCloudShares,
)
from src.apps.channels.soundcloud.tracks.app.interfaces.reads import (
    ISoundCloudTracks,
)
from src.apps.channels.threads.posts.app.interfaces.reads import IThreadsPosts
from src.apps.channels.tiktok.videos.app.interfaces.reads import ITikTokVideos
from src.apps.channels.x.posts.app.interfaces.reads import IXPosts
from src.apps.channels.x.spaces.app.interfaces.reads import IXSpaces
from src.apps.core.downloader.download.app.interfaces.preparation import (
    IDownloadPreparation,
)
from src.apps.core.downloader.download.domain.models.selections import (
    SelectedAsset,
)
from src.apps.core.downloader.links.app.interfaces.links import (
    ILinkInspectionService,
)
from src.apps.core.downloader.links.app.interfaces.redirects import (
    ILinkRedirect,
)
from src.bootstrap.api import create_api_app
from src.settings.config import DownloaderSettings
from src.shared.enums.media import MediaKind
from src.shared.media.results import MediaAsset, MediaCollection

pytestmark = pytest.mark.integration


@pytest.mark.parametrize(
    ("url", "contract", "operation", "args", "kwargs", "single"),
    [
        (
            "https://threads.net/@alvinfoo/post/DJULD4lpPsY",
            IThreadsPosts,
            "post",
            ("DJULD4lpPsY",),
            {},
            False,
        ),
        (
            "https://x.com/nasa/status/1234",
            IXPosts,
            "post",
            ("1234",),
            {},
            False,
        ),
        (
            "https://x.com/i/spaces/1eaKbrQbjoRKX",
            IXSpaces,
            "replay",
            ("1eaKbrQbjoRKX",),
            {},
            False,
        ),
        (
            "https://www.pinterest.com/pin/1234/",
            IPinterestPins,
            "pin",
            ("1234",),
            {},
            False,
        ),
        (
            "https://pin.it/abcDEF",
            IPinterestPins,
            "short_link",
            ("abcDEF",),
            {},
            False,
        ),
        (
            "https://soundcloud.com/artist/song",
            ISoundCloudTracks,
            "track",
            ("artist", "song"),
            {},
            False,
        ),
        (
            "https://soundcloud.com/artist/sets/album",
            ISoundCloudSets,
            "collection",
            ("artist", "album"),
            {},
            False,
        ),
        (
            "https://on.soundcloud.com/abcDEF",
            ISoundCloudShares,
            "short_link",
            ("abcDEF",),
            {},
            False,
        ),
        (
            "https://w.soundcloud.com/player/?url=https%3A//api.soundcloud.com/tracks/56161380",
            ISoundCloudTracks,
            "from_url",
            ("https://api-v2.soundcloud.com/tracks/56161380",),
            {},
            False,
        ),
        (
            "https://w.soundcloud.com/player/?url=https%3A//api.soundcloud.com/playlists/4110309",
            ISoundCloudSets,
            "from_url",
            ("https://api-v2.soundcloud.com/playlists/4110309",),
            {},
            False,
        ),
        (
            "https://www.tiktok.com/@artist/video/7548498378978168106",
            ITikTokVideos,
            "video",
            ("artist", "7548498378978168106"),
            {"max_height": None},
            False,
        ),
        (
            "https://www.tiktok.com/share/video/7548498378978168106",
            ITikTokVideos,
            "share",
            ("7548498378978168106",),
            {"max_height": None},
            False,
        ),
        (
            "https://vt.tiktok.com/ZSPKe7tTN/",
            ITikTokVideos,
            "video",
            ("artist", "7548498378978168106"),
            {"max_height": None},
            False,
        ),
        (
            "https://play.radiojavan.com/song/some-song",
            IRadioJavanRecordings,
            "song",
            ("some-song",),
            {},
            True,
        ),
        (
            "https://play.radiojavan.com/playlist/video/abcDEF",
            IRadioJavanPlaylists,
            "video_playlist",
            ("abcDEF",),
            {},
            False,
        ),
        (
            "https://rj.app/p/d840nN8p",
            IRadioJavanShares,
            "short_link",
            ("d840nN8p",),
            {"variant": "p"},
            False,
        ),
    ],
)
async def test_channel_route_calls_only_the_owning_operation(
    settings: DownloaderSettings,
    url: str,
    contract: type,
    operation: str,
    args: tuple[str, ...],
    kwargs: dict[str, str | None],
    single: bool,
) -> None:
    asset = MediaAsset("https://cdn.example/audio.mp3", MediaKind.AUDIO, "mp3")
    originals = MediaCollection(
        (asset,) if single or contract is ISoundCloudTracks else (asset, asset)
    )
    service = Mock(spec=contract)
    request = getattr(service, operation)
    stream = contract in (ISoundCloudSets, ISoundCloudShares)

    async def ordered():
        for item in originals.items:
            yield item

    request.return_value = (
        ordered() if stream else asset if single else originals
    )

    fixtures = Provider(scope=Scope.APP)
    fixtures.provide(lambda: service, provides=contract, override=True)
    redirects = Mock(spec=ILinkRedirect)
    redirects.location.return_value = (
        "https://www.tiktok.com/@artist/video/7548498378978168106"
    )
    fixtures.provide(lambda: redirects, provides=ILinkRedirect, override=True)
    app = create_api_app(settings, providers=(fixtures,))
    async with app.router.lifespan_context(app):
        container = app.state.dishka_container
        links = await container.get(ILinkInspectionService)
        preparation = await container.get(IDownloadPreparation)
        target = await links.resolve_final(url)
        actual = tuple([item async for item in preparation.prepare(target)])
        assert actual == tuple(SelectedAsset(item) for item in originals.items)
    if url == "https://vt.tiktok.com/ZSPKe7tTN/":
        redirects.location.assert_awaited_once_with(url)
    else:
        redirects.location.assert_not_awaited()
    if stream:
        request.assert_called_once_with(*args, **kwargs)
    else:
        request.assert_awaited_once_with(*args, **kwargs)
    assert len(service.mock_calls) == 1
