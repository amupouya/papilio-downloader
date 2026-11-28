from collections.abc import AsyncGenerator

from src.apps.channels.x.posts.app.interfaces.queries import IXPosts
from src.apps.channels.x.spaces.app.interfaces.queries import IXSpaces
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


class XDownloadSource:
    channel = DownloadChannel.X

    def __init__(self, posts: IXPosts, spaces: IXSpaces) -> None:
        self.posts = posts
        self.spaces = spaces

    async def select(
        self,
        target: LinkTarget,
        *,
        output_format: OutputFormat = OutputFormat.ORIGINAL,
    ) -> AsyncGenerator[SelectedAsset]:
        """Select original X post files or a replay using the parsed target."""
        identity = DownloadRouting.identity(target)
        match target.operation:
            case LinkOperation.POST:
                result = await self.posts.post(identity)
            case LinkOperation.SPACE:
                result = await self.spaces.replay(identity)
            case _:
                raise DownloadRouteError("unsupported_download_operation")
        for asset in result.items:
            yield SelectedAsset(asset)
