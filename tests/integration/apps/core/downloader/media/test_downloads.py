import pytest
from aiohttp import ClientSession, web
from aiohttp.test_utils import TestServer
from dishka import Provider, Scope, provide

from src.apps.core.downloader.media.app.interfaces.downloads import (
    IDownloaderMedia,
)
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
            transfer = await app.state.dishka_container.get(IDownloaderMedia)
            async with transfer.open(asset) as body:
                assert b"".join([part async for part in body.chunks]) == (
                    b"first.tssecond.ts"
                )
