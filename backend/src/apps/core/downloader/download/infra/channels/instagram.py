from collections.abc import AsyncGenerator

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
from src.apps.core.downloader.download.domain.errors import DownloadRouteError
from src.apps.core.downloader.download.domain.results.selections import (
    SelectedAsset,
)
from src.apps.core.downloader.download.domain.routing import DownloadRouting
from src.apps.core.downloader.links.domain.enums.operations import (
    LinkOperation,
)
from src.apps.core.downloader.links.domain.results.targets import LinkTarget
from src.apps.core.media.formats.domain.options import OutputFormat
from src.shared.enums.channels import DownloadChannel


class InstagramDownloadSource:
    channel = DownloadChannel.INSTAGRAM

    def __init__(
        self,
        posts: IInstagramPosts,
        reels: IInstagramReels,
        stories: IInstagramStories,
        highlights: IInstagramHighlights,
    ) -> None:
        self.posts = posts
        self.reels = reels
        self.stories = stories
        self.highlights = highlights

    async def select(
        self,
        target: LinkTarget,
        *,
        output_format: OutputFormat = OutputFormat.ORIGINAL,
    ) -> AsyncGenerator[SelectedAsset]:
        """Pass an Instagram target to its owning catalogue operation.

        Args:
            target: A classified Instagram link and its parsed identifiers.
        Returns:
            Every selected original item in the catalogue's order.
        Raises:
            DownloadRouteError: Missing identity or unsupported operation.
            MediaSourceError: The Instagram catalogue could not select media.
        """
        identity = DownloadRouting.identity(target)

        match target.operation:
            case LinkOperation.POST:
                media = await self.posts.post(identity)
            case LinkOperation.SHARED_POST:
                media = await self.posts.shared_post(identity)
            case LinkOperation.REEL:
                media = await self.reels.reel(identity)
            case LinkOperation.SHARED_REEL:
                media = await self.reels.shared_reel(identity)
            case LinkOperation.STORY:
                media = await self.stories.story(identity, target.member_id)
            case LinkOperation.HIGHLIGHT:
                media = await self.highlights.highlight(
                    identity, target.member_id
                )
            case _:
                raise DownloadRouteError("unsupported_download_operation")
        for asset in media.items:
            yield SelectedAsset(asset)
