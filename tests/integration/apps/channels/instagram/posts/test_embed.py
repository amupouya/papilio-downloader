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
async def test_public_embed_keeps_all_slides(
    settings: DownloaderSettings, video_url: bool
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
                method, server.make_url(target.path), headers=headers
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

    origin = web.Application()
    origin.router.add_get("/p/abc123/embed/", embed)
    async with TestServer(origin) as server, ClientSession() as session:
        app = create_api_app(settings, providers=(Fixtures(),))
        async with app.router.lifespan_context(app):
            posts = await app.state.dishka_container.get(IInstagramPosts)
            if not video_url:
                with pytest.raises(
                    MediaSourceError, match="incomplete_instagram_embed"
                ):
                    await posts.post("abc123")
            else:
                items = (await posts.post("abc123")).items
                assert [item.kind for item in items] == [
                    MediaKind.PHOTO,
                    MediaKind.VIDEO,
                ]
                assert items[1].url.endswith("/b.mp4")
