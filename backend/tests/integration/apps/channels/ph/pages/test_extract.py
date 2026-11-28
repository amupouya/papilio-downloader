import pytest
from aiohttp import ClientSession, web
from aiohttp.test_utils import TestServer

from src.apps.channels.ph.pages.domain.results.media import PageReadFailure
from src.apps.channels.ph.pages.infra.http.extractors import HTMLMediaExtractor
from src.shared.enums.manifests import ManifestFormat
from src.shared.infra.http.client import PublicHTTPClient
from src.shared.infra.http.network import PublicURL

pytestmark = pytest.mark.integration


@pytest.mark.parametrize("status", [200, 403])
async def test_extracts_media_and_manifest_without_fetching_them(
    status: int,
) -> None:
    async def page(_: web.Request) -> web.Response:
        return web.Response(
            text="""<base href="/assets/">
            <video poster="preview.jpg">
              <source src="clip.mp4?signed=a%2Bb" type="video/mp4">
              <source src="stream" type="application/vnd.apple.mpegurl">
              <source src="clip.mp4?signed=a%2Bb">
              <source src="http://127.0.0.1/private.mp4">
            </video>""",
            content_type="text/html",
            status=status,
        )

    app = web.Application()
    app.router.add_get("/page", page)
    async with TestServer(app) as server, ClientSession() as session:
        url = server.make_url("/page").with_host("localhost")
        assert url.port is not None
        urls = PublicURL(frozenset({80, url.port}))
        extractor = HTMLMediaExtractor(PublicHTTPClient(session, urls))
        result = await extractor.extract(str(url))
        assert not isinstance(result, PageReadFailure)
        assert [item.url for item in result] == [
            str(url.with_path("/assets/clip.mp4")) + "?signed=a%2Bb",
            str(url.with_path("/assets/stream")),
        ]
        assert [item.manifest_format for item in result] == [
            None,
            ManifestFormat.HLS,
        ]


@pytest.mark.parametrize(
    ("status", "content_type", "html", "expected"),
    [
        (200, "text/html", "<p>nothing attached</p>", ()),
        (200, "text/plain", "not html", PageReadFailure("expected_html")),
        (502, "text/html", "", PageReadFailure("http_error")),
        (
            200,
            "text/html",
            '<video src="clip.mp4"></video>' * 129,
            PageReadFailure("too_many_media_sources"),
        ),
    ],
)
async def test_empty_page_is_separate_from_read_failure(
    status: int,
    content_type: str,
    html: str,
    expected: tuple[()] | PageReadFailure,
) -> None:
    async def page(_: web.Request) -> web.Response:
        return web.Response(
            text=html, content_type=content_type, status=status
        )

    app = web.Application()
    app.router.add_get("/page", page)
    async with TestServer(app) as server, ClientSession() as session:
        url = server.make_url("/page").with_host("localhost")
        assert url.port is not None
        extractor = HTMLMediaExtractor(
            PublicHTTPClient(session, PublicURL(frozenset({url.port})))
        )
        assert await extractor.extract(str(url)) == expected
