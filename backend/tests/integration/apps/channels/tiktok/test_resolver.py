from collections.abc import AsyncGenerator, Mapping
from contextlib import asynccontextmanager

import pytest
from aiohttp import ClientResponse, ClientSession, web
from aiohttp.test_utils import TestServer
from yarl import URL

from src.apps.channels.tiktok.videos.infra.http.resolver import TikTokResolver
from src.shared.infra.http.client import PublicHTTPClient
from src.shared.infra.http.network import PublicURL
from src.shared.media.errors import MediaSourceError

pytestmark = pytest.mark.integration


@pytest.mark.parametrize("same_identity", [True, False])
@pytest.mark.parametrize("short", [False, True])
async def test_public_resolver_checks_identity_and_keeps_metadata(
    same_identity: bool,
    short: bool,
) -> None:
    source = "https://www.tiktok.com/@creator/video/7668090902816017671"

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
            assert url in {
                "https://resolver.example/api/",
                "https://vm.tiktok.com/short123/",
            }
            async with self.session.request(
                method,
                server.make_url(URL(url).path),
                headers=headers,
                data=data,
                allow_redirects=False,
            ) as response:
                yield response

    async def reply(request: web.Request) -> web.Response:
        assert dict(await request.post()) == {"url": source, "hd": "0"}
        return web.json_response(
            {
                "code": 0,
                "data": {
                    "id": "7668090902816017671"
                    if same_identity
                    else "1000000000000000000",
                    "title": "Original caption",
                    "play": "https://v16.tiktokcdn.com/public.mp4",
                    "author": {"nickname": "Creator", "unique_id": "creator"},
                    "play_count": 0,
                },
            }
        )

    app = web.Application()
    app.router.add_post("/api/", reply)

    async def short_link(_: web.Request) -> web.Response:
        raise web.HTTPFound(source + "?tracking=not-forwarded")

    app.router.add_get("/short123/", short_link)
    async with TestServer(app) as server, ClientSession() as session:
        resolver = TikTokResolver(
            FixtureHTTP(session, PublicURL()),
            URL("https://resolver.example/api/"),
        )
        url = (
            "https://vm.tiktok.com/short123/" if short else source
        ) + "?tracking=not-forwarded#fragment"
        if not same_identity:
            with pytest.raises(
                MediaSourceError, match="tiktok_resolver_identity_mismatch"
            ):
                await resolver.read(url, hosts=("tiktokcdn.com",))
        else:
            result = await resolver.read(url, hosts=("tiktokcdn.com",))
            assert result is not None
            assert result.items[0].metadata.description == "Original caption"
            assert result.items[0].metadata.author_id == "creator"
            assert result.items[0].metadata.views == 0
