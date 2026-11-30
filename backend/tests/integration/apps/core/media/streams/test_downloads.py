from collections.abc import AsyncGenerator, AsyncIterator
from contextlib import asynccontextmanager

import pytest
from aiohttp import ClientSession, web
from aiohttp.test_utils import TestServer
from dishka import Provider, Scope, provide

from src.apps.core.media.conversion.infra.ffmpeg.mux import MP4TrackMuxer
from src.apps.core.media.inspection.app.helper.files import MediaDescriptors
from src.apps.core.media.streams.app.interfaces.downloads import (
    IMediaStreams,
)
from src.apps.core.media.streams.app.pipelines.downloads import (
    MediaStreams,
)
from src.apps.core.media.streams.infra.http.streams import ManifestTransfer
from src.apps.core.media.streams.infra.http.transfers import MediaTransfer
from src.bootstrap.api import create_api_app
from src.settings.config import DownloaderSettings
from src.shared.enums.manifests import ManifestFormat
from src.shared.enums.media import MediaKind
from src.shared.infra.http.client import PublicHTTPClient
from src.shared.infra.http.network import PublicURL
from src.shared.media.results import MediaAsset

pytestmark = pytest.mark.integration


async def test_core_streams_manifest_without_channels(
    settings: DownloaderSettings,
) -> None:
    async def respond(request: web.Request) -> web.Response:
        name = request.match_info["name"]
        if name == "playlist":
            return web.Response(
                text="""#EXTM3U
#EXT-X-TARGETDURATION:5
#EXTINF:5,
first.ts
#EXTINF:5,
second.ts
#EXT-X-ENDLIST
""",
                content_type="application/vnd.apple.mpegurl",
            )
        return web.Response(body=name.encode())

    class FixtureHTTP(Provider):
        @provide(scope=Scope.APP, override=True)
        def http(self) -> PublicHTTPClient:
            return http

    fixture = web.Application()
    fixture.router.add_get("/{name}", respond)
    settings.app.modules.remove("src.apps.channels")
    async with TestServer(fixture) as server, ClientSession() as session:
        url = server.make_url("/playlist").with_host("localhost")
        assert url.port is not None
        http = PublicHTTPClient(session, PublicURL(frozenset({url.port})))
        asset = MediaAsset(
            url=str(url),
            kind=MediaKind.VIDEO,
            extension="ts",
            manifest=ManifestFormat.HLS,
        )
        app = create_api_app(settings, providers=(FixtureHTTP(),))
        async with app.router.lifespan_context(app):
            transfer = await app.state.dishka_container.get(IMediaStreams)
            async with transfer.open(asset) as body:
                assert b"".join([part async for part in body.chunks]) == (
                    b"first.tssecond.ts"
                )


@pytest.mark.parametrize(
    "audio_group",
    [
        "",
        ',AUDIO="sound"',
    ],
)
async def test_hls_reads_muxed_variant_without_unrelated_audio(
    settings: DownloaderSettings, audio_group: str
) -> None:
    requested = []

    async def respond(request: web.Request) -> web.Response:
        requested.append(request.path)
        if request.path == "/master.m3u8":
            return web.Response(
                text=(
                    "#EXTM3U\n"
                    '#EXT-X-MEDIA:TYPE=AUDIO,GROUP-ID="sound",NAME="Embedded"\n'
                    '#EXT-X-MEDIA:TYPE=AUDIO,GROUP-ID="sound",NAME="Alt",'
                    'URI="alternate.m3u8"\n'
                    '#EXT-X-MEDIA:TYPE=AUDIO,GROUP-ID="other",NAME="Other",'
                    'URI="unrelated.m3u8"\n'
                    f"#EXT-X-STREAM-INF:BANDWIDTH=900000{audio_group}\n"
                    "muxed.m3u8\n"
                    '#EXT-X-STREAM-INF:BANDWIDTH=200000,AUDIO="other"\n'
                    "lower.m3u8\n"
                )
            )
        if request.path == "/muxed.m3u8":
            return web.Response(
                text=(
                    "#EXTM3U\n#EXT-X-TARGETDURATION:3\n#EXTINF:3,\n"
                    "original.ts\n#EXT-X-ENDLIST\n"
                )
            )
        assert request.path == "/original.ts"
        return web.Response(body=b"muxed original")

    class FixtureHTTP(Provider):
        @provide(scope=Scope.APP, override=True)
        def http(self) -> PublicHTTPClient:
            return http

    fixture = web.Application()
    fixture.router.add_get("/{name}", respond)
    async with TestServer(fixture) as server, ClientSession() as session:
        url = server.make_url("/master.m3u8").with_host("localhost")
        assert url.port is not None
        http = PublicHTTPClient(session, PublicURL(frozenset({url.port})))
        asset = MediaAsset(
            url=str(url),
            kind=MediaKind.VIDEO,
            extension="ts",
            manifest=ManifestFormat.HLS,
        )
        app = create_api_app(settings, providers=(FixtureHTTP(),))
        async with app.router.lifespan_context(app):
            transfer = await app.state.dishka_container.get(IMediaStreams)
            async with transfer.open(asset) as body:
                assert b"".join([part async for part in body.chunks]) == (
                    b"muxed original"
                )
    assert requested == ["/master.m3u8", "/muxed.m3u8", "/original.ts"]


@pytest.mark.parametrize("separate_audio", [False, True])
async def test_dash_selects_a_representation_without_dropping_audio(
    settings: DownloaderSettings, separate_audio: bool
) -> None:
    audio = (
        '<AdaptationSet mimeType="audio/mp4"><Representation id="audio">'
        '<SegmentList><SegmentURL media="audio" /></SegmentList>'
        "</Representation></AdaptationSet>"
        if separate_audio
        else ""
    )
    requested: list[str] = []

    async def respond(request: web.Request) -> web.Response:
        name = request.match_info["name"]
        requested.append(name)
        if name == "dash.mpd":
            return web.Response(
                text=(
                    '<MPD><Period><AdaptationSet mimeType="video/mp4">'
                    '<Representation id="low" bandwidth="150000">'
                    '<SegmentList><SegmentURL media="low" /></SegmentList>'
                    "</Representation>"
                    '<Representation id="high" bandwidth="900000">'
                    '<SegmentList><SegmentURL media="high" /></SegmentList>'
                    f"</Representation></AdaptationSet>{audio}</Period></MPD>"
                )
            )
        return web.Response(body=name.encode())

    fixture = web.Application()
    fixture.router.add_get("/{name}", respond)
    async with TestServer(fixture) as server, ClientSession() as session:
        url = server.make_url("/dash.mpd").with_host("localhost")
        assert url.port is not None
        http = PublicHTTPClient(session, PublicURL(frozenset({url.port})))

        class RecordingMuxer:
            @asynccontextmanager
            async def open(
                self,
                video: AsyncIterator[bytes],
                audio: AsyncIterator[bytes],
                *,
                max_bytes: int,
            ) -> AsyncGenerator[AsyncIterator[bytes]]:
                assert b"".join([part async for part in video]) == b"high"
                assert b"".join([part async for part in audio]) == b"audio"

                async def result() -> AsyncIterator[bytes]:
                    yield b"muxed audio and video"

                yield result()

        media = MediaStreams(
            MediaTransfer(http, settings.storage),
            ManifestTransfer(http),
            settings.storage,
            RecordingMuxer(),
        )
        asset = MediaAsset(
            str(url), MediaKind.VIDEO, "mp4", manifest=ManifestFormat.DASH
        )
        if separate_audio:
            async with media.open(asset) as body:
                assert b"".join([part async for part in body.chunks]) == (
                    b"muxed audio and video"
                )
            assert requested == ["dash.mpd", "high", "audio"]
        else:
            async with media.open(asset) as body:
                assert (
                    b"".join([part async for part in body.chunks]) == b"high"
                )
            assert requested == ["dash.mpd", "high"]


async def test_dash_audio_only_uses_original_audio_container(
    settings: DownloaderSettings,
) -> None:
    async def respond(request: web.Request) -> web.Response:
        if request.path == "/dash.mpd":
            return web.Response(
                text=(
                    '<MPD><Period><AdaptationSet mimeType="audio/webm">'
                    '<Representation id="opus"><SegmentList>'
                    '<SegmentURL media="opus" />'
                    "</SegmentList></Representation>"
                    '</AdaptationSet><AdaptationSet mimeType="audio/mp4">'
                    '<Representation id="aac"><SegmentList>'
                    '<SegmentURL media="aac" /></SegmentList></Representation>'
                    "</AdaptationSet></Period></MPD>"
                )
            )
        return web.Response(body=request.path.encode())

    app = web.Application()
    app.router.add_get("/{name}", respond)
    async with TestServer(app) as server, ClientSession() as session:
        url = server.make_url("/dash.mpd").with_host("localhost")
        assert url.port is not None
        http = PublicHTTPClient(session, PublicURL(frozenset({url.port})))
        media = MediaStreams(
            MediaTransfer(http, settings.storage),
            ManifestTransfer(http),
            settings.storage,
            MP4TrackMuxer(),
        )
        asset = MediaAsset(
            str(url), MediaKind.VIDEO, "mp4", manifest=ManifestFormat.DASH
        )
        async with media.open(asset) as body:
            assert b"".join([chunk async for chunk in body.chunks]) == b"/aac"
            description = MediaDescriptors.describe(
                asset, media_type=body.media_type
            )
            assert description.name == "audio.m4a"
            assert description.mime_type == "audio/mp4"
