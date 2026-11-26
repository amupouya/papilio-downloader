from collections.abc import AsyncGenerator, Mapping
from contextlib import asynccontextmanager

import pytest
from aiohttp import ClientResponse, ClientSession, web
from aiohttp.test_utils import TestServer
from anyio import to_thread
from papilio.core.config import StorageConfig
from pydantic import SecretStr
from yt_dlp.networking import Request

from src.apps.channels.youtube.videos.app.pipelines.downloads import (
    VideoDownloads,
)
from src.apps.channels.youtube.videos.domain.dtos.downloads import VideoRequest
from src.apps.channels.youtube.videos.domain.enums.pages import VideoPage
from src.apps.channels.youtube.videos.domain.errors import VideoDownloadError
from src.apps.channels.youtube.videos.domain.results.downloads import (
    VideoDetails,
    VideoSource,
)
from src.apps.channels.youtube.videos.infra.catalogues.videos import (
    YouTubeCatalogue,
)
from src.apps.channels.youtube.videos.infra.http.transfers import VideoTransfer
from src.shared.infra.http.client import PublicHTTPClient
from src.shared.infra.http.network import PublicURL
from src.shared.infra.ytdlp.client import YTDLP
from src.shared.infra.ytdlp.engine import GuardedExtractor
from src.shared.infra.ytdlp.schemas import ExtractionRequest

pytestmark = pytest.mark.integration
_VIDEO = VideoDetails("abcdefghijk", "Sample", 360, 2)


class SourceCatalogue:
    def __init__(self, url: str) -> None:
        self.url = url

    async def select(
        self,
        request: VideoRequest,
        *,
        max_bytes: int,
        page: VideoPage = VideoPage.WATCH,
        session: SecretStr | None = None,
    ) -> VideoSource:
        assert request.video_id == _VIDEO.id
        assert max_bytes == 20
        assert page is VideoPage.WATCH
        assert session is None
        return VideoSource(_VIDEO, self.url, 10)


@pytest.mark.parametrize("short", [False, True])
async def test_streams_original_bytes_and_checks_completeness(
    short: bool,
) -> None:
    original = b"0123456789"

    async def fetch(request: web.Request) -> web.StreamResponse:
        assert request.raw_path == "/media?sig=a%2Bb"
        response = web.StreamResponse(headers={"Content-Type": "video/mp4"})
        await response.prepare(request)
        await response.write(original[:4] if short else original)
        return response

    routes = web.Application()
    routes.router.add_get("/media", fetch)
    async with TestServer(routes) as server, ClientSession() as session:
        target = server.make_url("/media")
        port = target.port
        assert port is not None
        client = PublicHTTPClient(session, PublicURL(frozenset({port})))
        service = VideoDownloads(
            SourceCatalogue(str(target) + "?sig=a%2Bb"),
            VideoTransfer(client),
            StorageConfig(
                path="unused",
                temp_dir="unused",
                max_file_size=20,
                allowed_extensions=[],
            ),
        )
        async with service.open(
            VideoRequest(video_id=_VIDEO.id, max_height=360)
        ) as item:
            assert item.video == _VIDEO
            assert item.size_bytes == 10
            if short:
                with pytest.raises(
                    VideoDownloadError, match="incomplete_video_response"
                ):
                    _ = [chunk async for chunk in item.chunks]
            else:
                assert (
                    b"".join([chunk async for chunk in item.chunks])
                    == original
                )


class FixtureExtractor(YTDLP):
    async def extract(self, request: ExtractionRequest) -> dict[str, object]:
        options = [
            (144, "mp4a.40.2", 10),
            (360, "mp4a.40.2", 80),
            (480, "none", 40),
            (720, "mp4a.40.2", 40),
        ]
        async with ClientSession() as session:
            with GuardedExtractor(
                PublicHTTPClient(session, PublicURL()), request
            ) as engine:
                result = engine.process_ie_result(
                    {
                        "id": _VIDEO.id,
                        "title": _VIDEO.title,
                        "duration": int(_VIDEO.duration_seconds),
                        "formats": [
                            {
                                "format_id": str(height),
                                "height": height,
                                "filesize": size,
                                "url": f"https://cdn.googlevideo.com/{height}",
                                "ext": "mp4",
                                "protocol": "https",
                                "vcodec": "avc1.42001E",
                                "acodec": audio,
                            }
                            for height, audio, size in options
                        ],
                    },
                    download=False,
                )
        assert isinstance(result, dict)
        return dict(result)


@pytest.mark.parametrize(("max_bytes", "expected"), [(100, 360), (20, 144)])
async def test_native_selection_excludes_split_and_over_budget_formats(
    max_bytes: int, expected: int
) -> None:
    source = await YouTubeCatalogue(FixtureExtractor()).select(
        VideoRequest(video_id=_VIDEO.id, max_height=480), max_bytes=max_bytes
    )
    assert source.video.height == expected


async def test_session_cookies_stay_on_their_youtube_host() -> None:
    observed = []

    async def origin(request: web.Request) -> web.Response:
        observed.append(
            (
                request.path,
                request.headers.get("Cookie"),
                request.headers.get("Authorization"),
                request.headers.get("X-Goog-AuthUser"),
            )
        )
        return web.Response(text="test")

    class FixtureHTTP(PublicHTTPClient):
        @asynccontextmanager
        async def request(
            self,
            method: str,
            url: str,
            *,
            headers: Mapping[str, str] | None = None,
            data: bytes | None = None,
        ) -> AsyncGenerator[ClientResponse]:
            target = self.urls.parse(url)
            async with self.session.request(
                method,
                server.make_url(target.path),
                headers=headers,
                data=data,
            ) as response:
                yield response

    web_app = web.Application()
    web_app.router.add_get("/{name}", origin)
    async with TestServer(web_app) as server, ClientSession() as session:
        native = ExtractionRequest(
            url="https://www.youtube.com/watch",
            extractor="Youtube",
            hosts=("youtube.com", "youtubei.googleapis.com"),
            format="best",
            youtube_session=SecretStr(
                "# Netscape HTTP Cookie File\n"
                ".youtube.com\tTRUE\t/\tTRUE\t0\tTEST\tallowed\n"
                ".googleapis.com\tTRUE\t/\tTRUE\t0\tTEST\tblocked\n"
            ),
        )
        with GuardedExtractor(
            FixtureHTTP(session, PublicURL()), native
        ) as extractor:
            for url in (
                "https://www.youtube.com/watch",
                "https://youtubei.googleapis.com/player",
                "https://m.youtube.com/mobile",
            ):
                response = await to_thread.run_sync(
                    extractor.urlopen,
                    Request(
                        url,
                        headers={
                            "Authorization": "test-auth",
                            "X-Goog-AuthUser": "0",
                        },
                    ),
                )
                assert response.read() == b"test"
                response.close()
    assert observed == [
        ("/watch", "TEST=allowed", "test-auth", "0"),
        ("/player", None, "test-auth", "0"),
        ("/mobile", "TEST=allowed", None, None),
    ]
