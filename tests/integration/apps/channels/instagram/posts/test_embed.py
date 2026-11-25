from collections.abc import AsyncGenerator, Mapping
from contextlib import asynccontextmanager
from json import dumps

import pytest
from aiohttp import ClientResponse, ClientSession, web
from aiohttp.test_utils import TestServer
from dishka import Provider, Scope, provide

from src.apps.channels.instagram.posts.app.interfaces.queries import (
    IInstagramPosts,
)
from src.bootstrap.api import create_api_app
from src.settings.config import DownloaderSettings
from src.shared.enums.media import MediaKind
from src.shared.infra.gallerydl.client import GalleryDL
from src.shared.infra.gallerydl.schemas import GalleryRequest
from src.shared.infra.http.client import PublicHTTPClient
from src.shared.infra.http.network import PublicURL
from src.shared.media.errors import MediaSourceError

pytestmark = pytest.mark.integration


@pytest.mark.parametrize("video_url", [True, False])
@pytest.mark.parametrize("shared", [False, True])
async def test_public_embed_keeps_all_slides(
    settings: DownloaderSettings, video_url: bool, shared: bool
) -> None:
    class LoginRequired(GalleryDL):
        async def extract(self, request: GalleryRequest) -> dict[str, object]:
            raise AssertionError("Public embeds need no provider login")

    class LocalHTTP(PublicHTTPClient):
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
            assert target.host == "www.instagram.com"
            async with self.session.request(
                method,
                server.make_url(target.path),
                headers=headers,
                allow_redirects=False,
            ) as response:
                yield response

    class Fixtures(Provider):
        @provide(scope=Scope.APP, override=True)
        def gallery(self) -> GalleryDL:
            return LoginRequired.__new__(LoginRequired)

        @provide(scope=Scope.APP, override=True)
        def http(self) -> PublicHTTPClient:
            return LocalHTTP(session, PublicURL())

    async def embed(_: web.Request) -> web.Response:
        photo = {
            "is_video": False,
            "display_url": "https://cdninstagram.com/a.jpg",
        }
        video = {
            "is_video": True,
            "display_url": "https://cdninstagram.com/b.jpg",
        }
        if video_url:
            video["video_url"] = "https://cdninstagram.com/b.mp4"
        root = {
            "shortcode": "abc123",
            "__typename": "GraphSidecar",
            "is_video": False,
            "edge_sidecar_to_children": {
                "edges": [{"node": photo}, {"node": video}]
            },
        }
        data = dumps({"gql_data": {"shortcode_media": root}})
        return web.Response(
            text=f'<script>x({{"contextJSON":{dumps(data)}}})</script>'
        )

    async def share(_: web.Request) -> web.Response:
        raise web.HTTPFound("https://www.instagram.com/p/abc123/?igsh=public")

    origin = web.Application()
    origin.router.add_get("/p/abc123/embed/", embed)
    origin.router.add_get("/share/p/share123/", share)
    async with TestServer(origin) as server, ClientSession() as session:
        app = create_api_app(settings, providers=(Fixtures(),))
        async with app.router.lifespan_context(app):
            posts = await app.state.dishka_container.get(IInstagramPosts)
            read, key = (
                (posts.shared_post, "share123")
                if shared
                else (posts.post, "abc123")
            )
            if not video_url:
                with pytest.raises(
                    MediaSourceError, match="incomplete_instagram_embed"
                ):
                    await read(key)
            else:
                items = (await read(key)).items
                assert [item.kind for item in items] == [
                    MediaKind.PHOTO,
                    MediaKind.VIDEO,
                ]
                assert items[1].url.endswith("/b.mp4")
