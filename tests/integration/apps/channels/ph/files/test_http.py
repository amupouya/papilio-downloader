from asyncio import Event, timeout
from collections.abc import AsyncGenerator

import pytest
from aiohttp import ClientSession, web
from aiohttp.test_utils import BaseTestServer, TestServer

from src.apps.channels.ph.files.domain.results.sources import (
    ManifestSource,
    PageSource,
    RemoteFile,
    SourceRedirect,
)
from src.apps.channels.ph.files.infra.http.clients import HTTPFileSource
from src.shared.enums.manifests import ManifestFormat
from src.shared.infra.http.client import PublicHTTPClient
from src.shared.infra.http.errors import PublicHTTPError
from src.shared.infra.http.network import (
    PublicConnector,
    PublicResolver,
    PublicURL,
)

pytestmark = pytest.mark.integration


@pytest.fixture
async def body_ready() -> Event:
    return Event()


@pytest.fixture
async def origin(body_ready: Event) -> AsyncGenerator[BaseTestServer]:
    async def media(request: web.Request) -> web.Response:
        assert request.raw_path == "/signed?token=a%2Fb%2B%3D"
        return web.Response(
            body=b"original bytes",
            headers={"Content-Disposition": 'attachment; filename="clip.mp4"'},
        )

    async def stream(request: web.Request) -> web.StreamResponse:
        response = web.StreamResponse()
        await response.prepare(request)
        if request.path == "/delayed-body":
            await body_ready.wait()
        await response.write(b"12345")
        await response.write(b"67890")
        return response

    async def inspect_page(request: web.Request) -> web.Response:
        match request.match_info["case"]:
            case "redirect":
                raise web.HTTPFound(location="https://example.com/watch?a=%2B")
            case "private-redirect":
                raise web.HTTPFound(location="http://127.0.0.1/video")
            case "refused":
                raise web.HTTPForbidden()
            case "unavailable":
                raise web.HTTPNotFound()
            case "manifest":
                return web.Response(
                    content_type="application/vnd.apple.mpegurl"
                )
            case _:
                return web.Response(content_type="text/html")

    app = web.Application()
    app.router.add_get("/signed", media)
    app.router.add_get("/unknown-length", stream)
    app.router.add_get("/delayed-body", stream)
    app.router.add_get("/{case}", inspect_page)
    async with TestServer(app) as server:
        yield server


@pytest.fixture
def urls(origin: BaseTestServer) -> PublicURL:
    port = origin.make_url("/").port
    assert port is not None
    return PublicURL(frozenset({80, 443, port}))


@pytest.fixture
async def source(urls: PublicURL) -> AsyncGenerator[HTTPFileSource]:
    async with ClientSession() as session:
        yield HTTPFileSource(PublicHTTPClient(session, urls))


async def test_preserves_signed_query_and_original_bytes(
    origin: BaseTestServer, source: HTTPFileSource
) -> None:
    url = str(origin.make_url("/signed")) + "?token=a%2Fb%2B%3D"
    async with source.open(url, max_bytes=14) as result:
        assert isinstance(result, RemoteFile)
        assert result.filename == "clip.mp4"
        assert result.size_bytes == 14
        assert (
            b"".join([chunk async for chunk in result.chunks])
            == b"original bytes"
        )


@pytest.mark.parametrize("case", ["html", "manifest", "refused"])
async def test_requests_extraction_for_pages_and_refusals(
    origin: BaseTestServer, source: HTTPFileSource, case: str
) -> None:
    url = str(origin.make_url(f"/{case}"))
    async with source.open(url, max_bytes=10) as result:
        if case == "manifest":
            assert result == ManifestSource(url, ManifestFormat.HLS)
        else:
            assert result == PageSource(url)


async def test_returns_redirect_without_fetching_destination(
    origin: BaseTestServer, source: HTTPFileSource
) -> None:
    async with source.open(
        str(origin.make_url("/redirect")), max_bytes=30
    ) as result:
        assert result == SourceRedirect(url="https://example.com/watch?a=%2B")


async def test_private_redirect_is_rejected(
    origin: BaseTestServer, source: HTTPFileSource
) -> None:
    with pytest.raises(PublicHTTPError, match="unsafe_destination"):
        async with source.open(
            str(origin.make_url("/private-redirect")), max_bytes=30
        ):
            pytest.fail("The private destination must be rejected")


async def test_enforces_bound_for_chunked_responses(
    origin: BaseTestServer, source: HTTPFileSource
) -> None:
    with pytest.raises(PublicHTTPError, match="file_too_large"):
        async with source.open(
            str(origin.make_url("/unknown-length")), max_bytes=7
        ) as result:
            assert isinstance(result, RemoteFile)
            async for _ in result.chunks:
                pass


async def test_opens_stream_before_first_body_byte(
    origin: BaseTestServer, source: HTTPFileSource, body_ready: Event
) -> None:
    try:
        async with (
            timeout(2),
            source.open(
                str(origin.make_url("/delayed-body")), max_bytes=10
            ) as result,
        ):
            assert isinstance(result, RemoteFile)
            body_ready.set()
            assert (
                b"".join([chunk async for chunk in result.chunks])
                == b"1234567890"
            )
    finally:
        body_ready.set()


async def test_http_404_does_not_request_extraction(
    origin: BaseTestServer, source: HTTPFileSource
) -> None:
    with pytest.raises(PublicHTTPError, match="http_error") as failure:
        async with source.open(
            str(origin.make_url("/unavailable")), max_bytes=30
        ):
            pytest.fail("An HTTP 404 cannot be read as a source")
    assert failure.value.status == 404


@pytest.mark.parametrize("hostname", ["localhost", "127.0.0.1"])
async def test_public_pool_rejects_loopback_via_dns_or_literal(
    origin: BaseTestServer, urls: PublicURL, hostname: str
) -> None:
    resolver = PublicResolver()
    try:
        connector = PublicConnector(resolver, limit=2)
        async with ClientSession(connector=connector) as session:
            source = HTTPFileSource(PublicHTTPClient(session, urls))
            url = str(origin.make_url("/unavailable").with_host(hostname))
            with pytest.raises(PublicHTTPError, match="unsafe_destination"):
                async with source.open(url, max_bytes=30):
                    pytest.fail("The public pool must reject loopback")
    finally:
        await resolver.close()
