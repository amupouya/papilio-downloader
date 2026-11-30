from typing import Literal

import pytest
from dishka import Provider, Scope, provide

from src.apps.core.downloader.download.app.interfaces.preparation import (
    IDownloadPreparation,
)
from src.apps.core.downloader.download.domain.errors import DownloadRouteError
from src.apps.core.downloader.links.app.interfaces.links import (
    ILinkInspectionService,
)
from src.bootstrap.api import create_api_app
from src.settings.config import DownloaderSettings
from src.shared.infra.gallerydl.client import GalleryDL
from src.shared.infra.gallerydl.schemas import GalleryRequest
from src.shared.infra.instagram.client import InstagramEmbed
from src.shared.infra.instagram.feed import InstagramReelFeed
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaCollection

pytestmark = pytest.mark.integration


@pytest.mark.parametrize(
    ("path", "source_path", "extensions"),
    [
        ("p/abc123", "p/abc123/", ("jpg", "mp4")),
        ("p/abc123/embed/captioned", "p/abc123/", ("jpg", "mp4")),
        ("share/p/abc123", "share/p/abc123/", ("jpg", "mp4")),
        ("reels/abc123", "reel/abc123/", ("mp4",)),
        ("nasa/reel/abc123/embed", "reel/abc123/", ("mp4",)),
        ("share/reel/abc123", "share/reel/abc123/", ("mp4",)),
        ("stories/nasa", "stories/nasa/", ("jpg", "mp4")),
        ("stories/nasa/314159", "stories/nasa/314159/", ("mp4",)),
        (
            "stories/highlights/1234",
            "stories/highlights/1234/",
            ("jpg", "mp4"),
        ),
        (
            "s/aGlnaGxpZ2h0OjEyMzQ?story_media_id=314159",
            "s/aGlnaGxpZ2h0OjEyMzQ?story_media_id=314159",
            ("mp4",),
        ),
    ],
)
async def test_resolved_instagram_operation_prepares_original_items(
    settings: DownloaderSettings,
    path: str,
    source_path: str,
    extensions: tuple[str, ...],
) -> None:
    requested: list[str] = []
    originals = tuple(
        f"https://cdninstagram.com/{index}.{extension}"
        for index, extension in enumerate(extensions, start=1)
    )

    class FixtureGallery(GalleryDL):
        async def extract(self, request: GalleryRequest) -> dict[str, object]:
            requested.append(request.url)
            assert request.category == "instagram"
            return {"items": [{"url": url} for url in originals]}

    class UnavailableEmbed(InstagramEmbed):
        async def read(
            self, page: Literal["p", "reel"], code: str
        ) -> MediaCollection | None:
            return None

        async def shared(
            self, page: Literal["p", "reel"], code: str
        ) -> MediaCollection | None:
            return None

    class Fixtures(Provider):
        @provide(scope=Scope.APP, override=True)
        def embeds(self) -> InstagramEmbed:
            return UnavailableEmbed.__new__(UnavailableEmbed)

        @provide(scope=Scope.APP, override=True)
        def gallery(self) -> GalleryDL:
            return FixtureGallery.__new__(FixtureGallery)

        @provide(scope=Scope.APP, override=True)
        def feed(self) -> InstagramReelFeed:
            class BlockedFeed(InstagramReelFeed):
                async def highlight(
                    self, highlight_id: str, member_id: str | None
                ) -> MediaCollection:
                    raise MediaSourceError("catalogue_http_403")

            return BlockedFeed.__new__(BlockedFeed)

    app = create_api_app(settings, providers=(Fixtures(),))
    async with app.router.lifespan_context(app):
        container = app.state.dishka_container
        links = await container.get(ILinkInspectionService)
        download = await container.get(IDownloadPreparation)
        target = links.resolve(f"https://www.instagram.com/{path}")
        selection = [item async for item in download.prepare(target)]

    assert requested == [f"https://www.instagram.com/{source_path}"]
    assert (
        tuple(item.asset.url for item in selection if item.kind == "asset")
        == originals
    )


@pytest.mark.parametrize(
    ("url", "failure"),
    [
        ("https://bit.ly/abc123", "unresolved_download_link"),
        (
            "https://www.youtube.com/results?search_query=music",
            "not_a_download",
        ),
    ],
)
async def test_unavailable_download_does_not_fall_back(
    settings: DownloaderSettings, url: str, failure: str
) -> None:
    app = create_api_app(settings)
    async with app.router.lifespan_context(app):
        container = app.state.dishka_container
        links = await container.get(ILinkInspectionService)
        download = await container.get(IDownloadPreparation)
        with pytest.raises(DownloadRouteError, match=failure):
            await anext(download.prepare(links.resolve(url)))


async def test_core_resolves_download_service_without_channels(
    settings: DownloaderSettings,
) -> None:
    settings.app.modules.remove("src.apps.channels")
    app = create_api_app(settings)
    async with app.router.lifespan_context(app):
        container = app.state.dishka_container
        links = await container.get(ILinkInspectionService)
        download = await container.get(IDownloadPreparation)
        with pytest.raises(
            DownloadRouteError, match="download_channel_unavailable"
        ):
            await anext(
                download.prepare(
                    links.resolve("https://www.instagram.com/p/abc123/")
                )
            )
