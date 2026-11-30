from collections.abc import AsyncGenerator

from src.apps.channels.threads.posts.app.interfaces.reads import IThreadsPosts
from src.apps.core.downloader.download.domain.models.selections import (
    SelectedAsset,
)
from src.apps.core.downloader.download.domain.routing import DownloadRouting
from src.apps.core.downloader.links.domain.models.events import LinkTarget
from src.apps.core.media.formats.domain.enums.format import OutputFormat
from src.shared.enums.channels import DownloadChannel


class ThreadsDownloadSource:
    channel = DownloadChannel.THREADS

    def __init__(self, posts: IThreadsPosts) -> None:
        self.posts = posts

    async def select(
        self,
        target: LinkTarget,
        *,
        output_format: OutputFormat = OutputFormat.ORIGINAL,
    ) -> AsyncGenerator[SelectedAsset]:
        """Yield the selected post media through the common download path."""
        result = await self.posts.post(DownloadRouting.identity(target))
        for asset in result.items:
            yield SelectedAsset(asset)
