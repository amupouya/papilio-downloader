from collections.abc import AsyncGenerator
from contextlib import aclosing, asynccontextmanager
from unittest.mock import Mock

import pytest
from dishka import Provider, Scope, provide

from src.apps.channels.ph.files.app.interfaces.sources import IFileSource
from src.apps.channels.ph.files.domain.results.sources import (
    FileSource,
    RemoteFile,
    SourceRedirect,
)
from src.apps.channels.spotify.catalogue.app.interfaces.downloads import (
    ISpotifyDownloads,
)
from src.apps.channels.spotify.catalogue.domain.results.recordings import (
    CollectionRecording,
    UnavailableRecording,
)
from src.apps.channels.spotify.tracks.domain.results.matches import (
    SpotifyMatch,
)
from src.apps.channels.spotify.tracks.domain.results.tracks import SpotifyTrack
from src.apps.core.downloader.credentials.app.interfaces.cookies import (
    IYouTubeSession,
)
from src.apps.core.downloader.download.app.interfaces.preparation import (
    IDownloadPreparation,
)
from src.apps.core.downloader.download.domain.errors import DownloadRouteError
from src.apps.core.downloader.download.domain.results.selections import (
    SelectedAsset,
    UnavailableAsset,
)
from src.apps.core.downloader.links.app.interfaces.links import (
    ILinkInspectionService,
)
from src.apps.core.downloader.links.app.interfaces.redirects import (
    ILinkRedirect,
)
from src.bootstrap.api import create_api_app
from src.settings.config import DownloaderSettings
from src.shared.enums.channels import DownloadChannel
from src.shared.enums.media import MediaKind
from src.shared.media.results import MediaAsset

pytestmark = pytest.mark.integration


async def test_ph_redirect_reclassifies_and_borrows_one_open_file(
    settings: DownloaderSettings,
) -> None:
    events: list[tuple[str, str]] = []
    source_url = "https://example.com/redirect"
    file_url = "https://files.example.com/report.pdf"

    class Files:
        @asynccontextmanager
        async def open(
            self, url: str, *, max_bytes: int
        ) -> AsyncGenerator[FileSource]:
            assert max_bytes == settings.storage.max_file_size
            events.append(("open", url))

            async def chunks() -> AsyncGenerator[bytes]:
                assert events[-1] == ("open", file_url)
                yield b"test pdf"

            try:
                if url == source_url:
                    yield SourceRedirect(file_url)
                else:
                    assert url == file_url
                    yield RemoteFile(
                        "report.pdf", "application/pdf", 8, chunks()
                    )
            finally:
                events.append(("close", url))

    class Fixtures(Provider):
        files = provide(
            Files, scope=Scope.APP, provides=IFileSource, override=True
        )

    app = create_api_app(settings, providers=(Fixtures(),))
    async with app.router.lifespan_context(app):
        container = app.state.dishka_container
        links = await container.get(ILinkInspectionService)
        preparation = await container.get(IDownloadPreparation)
        async with aclosing(
            preparation.prepare(links.resolve(source_url))
        ) as selected:
            item = await anext(selected)
            assert item.kind == "borrowed"
            assert (
                item.filename == "report.pdf"
                and item.mime_type == "application/pdf"
            )
            assert [part async for part in item.body.chunks] == [b"test pdf"]
    assert events == [
        ("open", source_url),
        ("close", source_url),
        ("open", file_url),
        ("close", file_url),
    ]


async def test_source_redirect_limit_does_not_resolve_another_link(
    settings: DownloaderSettings,
) -> None:
    base = "https://files.example.org"
    visited: list[str] = []

    class Files:
        @asynccontextmanager
        async def open(
            self, url: str, *, max_bytes: int
        ) -> AsyncGenerator[FileSource]:
            visited.append(url)
            destination = (
                f"{base}/{len(visited)}"
                if len(visited) <= 5
                else "https://t.co/next"
            )
            yield SourceRedirect(destination)

    class Redirects:
        async def location(self, url: str) -> str:
            pytest.fail(
                f"Unexpected request past source redirect limit: {url}"
            )

    class Fixtures(Provider):
        files = provide(
            Files, scope=Scope.APP, provides=IFileSource, override=True
        )
        redirects = provide(
            Redirects, scope=Scope.APP, provides=ILinkRedirect, override=True
        )

    app = create_api_app(settings, providers=(Fixtures(),))
    async with app.router.lifespan_context(app):
        links = await app.state.dishka_container.get(ILinkInspectionService)
        preparation = await app.state.dishka_container.get(
            IDownloadPreparation
        )
        with pytest.raises(
            DownloadRouteError, match="download_redirect_limit"
        ):
            await anext(preparation.prepare(links.resolve(f"{base}/0")))
    assert visited == [f"{base}/{index}" for index in range(6)]


async def test_spotify_handoff_is_lazy_and_keeps_missing_positions(
    settings: DownloaderSettings,
) -> None:
    visits: list[int] = []
    audio = MediaAsset(
        "https://media.sndcdn.com/track.mp3", MediaKind.AUDIO, "mp3"
    )
    match = SpotifyMatch(
        SpotifyTrack("track", "Recording", ("Artist",), 180),
        audio,
        DownloadChannel.SOUNDCLOUD,
    )

    async def recordings() -> AsyncGenerator[CollectionRecording]:
        visits.append(1)
        yield match
        visits.append(2)
        yield UnavailableRecording(
            match.track, "spotify_recording_match_unavailable"
        )
        visits.append(3)
        yield match

    service = Mock(spec=ISpotifyDownloads)
    service.playlist.return_value = recordings()
    sessions = Mock(spec=IYouTubeSession)
    sessions.read.return_value = None
    provider = Provider(scope=Scope.APP)
    provider.provide(
        lambda: service, provides=ISpotifyDownloads, override=True
    )
    provider.provide(lambda: sessions, provides=IYouTubeSession, override=True)
    app = create_api_app(settings, providers=(provider,))
    async with app.router.lifespan_context(app):
        container = app.state.dishka_container
        links = await container.get(ILinkInspectionService)
        preparation = await container.get(IDownloadPreparation)
        async with aclosing(
            preparation.prepare(
                links.resolve(
                    "https://open.spotify.com/playlist/4QCVdnw8RHap7Bq6sgeCRD"
                )
            )
        ) as selected:
            assert await anext(selected) == SelectedAsset(audio)
            assert visits == [1]
            assert await anext(selected) == UnavailableAsset(
                "spotify_recording_match_unavailable"
            )
            assert visits == [1, 2]
            assert [item async for item in selected] == [SelectedAsset(audio)]
    assert visits == [1, 2, 3]
