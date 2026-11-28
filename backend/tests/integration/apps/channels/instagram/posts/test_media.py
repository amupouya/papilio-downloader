from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Literal

import pytest
from aiohttp import ClientResponse, ClientSession, web
from aiohttp.test_utils import TestServer
from dishka import Provider, Scope, provide

from src.apps.channels.instagram.highlights.app.interfaces.queries import (
    IInstagramHighlights,
)
from src.apps.channels.instagram.posts.app.interfaces.queries import (
    IInstagramPosts,
)
from src.apps.channels.instagram.reels.app.interfaces.queries import (
    IInstagramReels,
)
from src.apps.channels.instagram.stories.app.interfaces.queries import (
    IInstagramStories,
)
from src.apps.core.media.streams.app.interfaces.downloads import (
    IMediaStreams,
)
from src.bootstrap.api import create_api_app
from src.settings.config import DownloaderSettings
from src.shared.enums.media import MediaKind
from src.shared.infra.gallerydl.client import GalleryDL
from src.shared.infra.gallerydl.schemas import GalleryRequest
from src.shared.infra.http.client import PublicHTTPClient
from src.shared.infra.http.network import PublicURL
from src.shared.infra.instagram.client import InstagramEmbed
from src.shared.infra.instagram.feed import InstagramReelFeed
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection

pytestmark = pytest.mark.integration

_FILES = {
    "/first.jpg": (b"original JPEG", "image/jpeg"),
    "/second.mp4": (b"original MP4", "video/mp4"),
    "/third.webp": (b"original WebP", "image/webp"),
}
_ITEMS = [
    {"url": f"https://cdninstagram.com{path}", "filesize": len(data)}
    for path, (data, _) in _FILES.items()
]


class UnavailableEmbed(InstagramEmbed):
    async def read(
        self, page: Literal["p", "reel"], code: str
    ) -> MediaCollection | None:
        return None

    async def shared(
        self, page: Literal["p", "reel"], code: str
    ) -> MediaCollection | None:
        return None


async def test_post_downloads_every_slide_in_source_order(
    settings: DownloaderSettings,
) -> None:
    class AlbumGallery(GalleryDL):
        async def extract(self, request: GalleryRequest) -> dict[str, object]:
            assert request.url == "https://www.instagram.com/p/abc123/"
            assert request.category == "instagram"
            return {"items": _ITEMS}

    class FixtureHTTP(PublicHTTPClient):
        @asynccontextmanager
        async def open(
            self,
            url: str,
            *,
            follow_redirects: bool = False,
            byte_range: str | None = None,
            user_agent: str | None = None,
        ) -> AsyncGenerator[ClientResponse]:
            async with self.session.get(
                server.make_url(self.urls.parse(url).path)
            ) as response:
                yield response

    class Fixtures(Provider):
        embed = provide(
            UnavailableEmbed,
            provides=InstagramEmbed,
            scope=Scope.APP,
            override=True,
        )

        @provide(scope=Scope.APP, override=True)
        def gallery(self) -> GalleryDL:
            return AlbumGallery.__new__(AlbumGallery)

        @provide(scope=Scope.APP, override=True)
        def http(self) -> PublicHTTPClient:
            return FixtureHTTP(session, PublicURL())

    async def media(request: web.Request) -> web.Response:
        payload, content_type = _FILES[request.path]
        return web.Response(body=payload, content_type=content_type)

    service = web.Application()
    service.router.add_get("/{file}", media)
    async with TestServer(service) as server, ClientSession() as session:
        app = create_api_app(settings, providers=(Fixtures(),))
        async with app.router.lifespan_context(app):
            container = app.state.dishka_container
            posts = await container.get(IInstagramPosts)
            transfer = await container.get(IMediaStreams)
            selected = await posts.post("abc123")
            assert [item.kind for item in selected.items] == [
                MediaKind.PHOTO,
                MediaKind.VIDEO,
                MediaKind.PHOTO,
            ]
            bodies = []
            for item in selected.items:
                async with transfer.open(item) as body:
                    bodies.append(
                        b"".join([part async for part in body.chunks])
                    )
            assert bodies == [value[0] for value in _FILES.values()]


@pytest.mark.parametrize(
    "feed_error", ["catalogue_http_403", "instagram_public_reel_unavailable"]
)
async def test_story_highlight_and_reel_use_different_native_routes(
    settings: DownloaderSettings,
    feed_error: str,
) -> None:
    requested: list[str] = []

    class StoryGallery(GalleryDL):
        async def extract(self, request: GalleryRequest) -> dict[str, object]:
            requested.append(request.url)
            return {"items": [_ITEMS[1]]}

    class GalleryFixture(Provider):
        embed = provide(
            UnavailableEmbed,
            provides=InstagramEmbed,
            scope=Scope.APP,
            override=True,
        )

        @provide(scope=Scope.APP, override=True)
        def gallery(self) -> GalleryDL:
            return StoryGallery.__new__(StoryGallery)

        @provide(scope=Scope.APP, override=True)
        def feed(self) -> InstagramReelFeed:
            class BlockedFeed(InstagramReelFeed):
                async def highlight(
                    self, highlight_id: str, member_id: str | None
                ) -> MediaCollection:
                    raise MediaSourceError(feed_error)

            return BlockedFeed.__new__(BlockedFeed)

    app = create_api_app(settings, providers=(GalleryFixture(),))
    async with app.router.lifespan_context(app):
        container = app.state.dishka_container
        reels = await container.get(IInstagramReels)
        stories = await container.get(IInstagramStories)
        highlights = await container.get(IInstagramHighlights)
        await reels.reel("abc123")
        await stories.story("nasa")
        await stories.story("nasa", "314159")
        await highlights.highlight("1234")
        await highlights.highlight("1234", "314159")
        with pytest.raises(MediaSourceError, match="invalid_source_identity"):
            await stories.story("nasa/?bad")
    assert requested == [
        "https://www.instagram.com/reel/abc123/",
        "https://www.instagram.com/stories/nasa/",
        "https://www.instagram.com/stories/nasa/314159/",
        "https://www.instagram.com/stories/highlights/1234/",
        "https://www.instagram.com/s/aGlnaGxpZ2h0OjEyMzQ?story_media_id=314159",
    ]
