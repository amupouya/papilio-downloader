from collections.abc import AsyncGenerator
from contextlib import aclosing

from src.apps.core.downloader.download.app.interfaces.preparation import (
    IDownloadPreparation,
)
from src.apps.core.downloader.download.app.interfaces.storage import (
    IDownloadTransfer,
)
from src.apps.core.downloader.download.domain.results.files import DownloadItem
from src.apps.core.downloader.links.domain.results.targets import LinkTarget
from src.shared.media.errors import MediaSourceError


class DownloadPipeline:
    def __init__(
        self,
        preparation: IDownloadPreparation,
        transfer: IDownloadTransfer,
    ) -> None:
        self.preparation = preparation
        self.transfer = transfer

    async def store(
        self,
        target: LinkTarget,
        *,
        download_id: int | None = None,
    ) -> AsyncGenerator[DownloadItem]:
        """Select and store the originals in source order.

        Args:
            target: Route already resolved by Links.
            download_id: Owning job when a queued upload is needed.
        Yields:
            Each committed file or a definite source failure at its position.
        Raises:
            LinkError: A redirect from the source is invalid.
            DownloadRouteError: No channel handles the resolved operation.
            MediaSourceError: The source selection is unavailable or empty.
            Exception: An infrastructure or storage failure aborted the run.
        """
        position = 0
        async with aclosing(self.preparation.prepare(target)) as selection:
            async for item in selection:
                position += 1
                result = await self.transfer.store(
                    position, item, download_id=download_id
                )
                yield result
        if not position:
            raise MediaSourceError("empty_download_selection")
