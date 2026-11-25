from collections.abc import AsyncIterator

from src.apps.core.downloader.download.app.interfaces.preparation import (
    IDownloadPreparation,
)
from src.apps.core.downloader.download.app.interfaces.storage import (
    IDownloadFileStorage,
)
from src.apps.core.downloader.download.domain.results.files import (
    DownloadFailed,
    DownloadItem,
)
from src.apps.core.downloader.links.domain.results.targets import LinkTarget
from src.apps.core.downloader.media.app.interfaces.downloads import (
    IDownloaderMedia,
)
from src.shared.media.errors import MediaSourceError


class DownloadPipeline:
    def __init__(
        self,
        preparation: IDownloadPreparation,
        media: IDownloaderMedia,
        storage: IDownloadFileStorage,
    ) -> None:
        self.preparation = preparation
        self.media = media
        self.storage = storage

    async def store(self, target: LinkTarget) -> AsyncIterator[DownloadItem]:
        """Store the selected original assets in source order.

        Args:
            target: Final channel and operation selected by Links.
        Yields:
            Each committed file or a definite source failure at its position.
        Raises:
            DownloadRouteError: No channel handles this operation.
            MediaSourceError: The source selection is unavailable or empty.
            Exception: An infrastructure or storage failure aborted the run.
        """
        selection = await self.preparation.prepare(target)
        if not selection.items:
            raise MediaSourceError("empty_download_selection")
        for position, asset in enumerate(selection.items, 1):
            result: DownloadItem
            try:
                async with self.media.open(asset) as body:
                    result = await self.storage.store(position, asset, body)
            except MediaSourceError as error:
                result = DownloadFailed(position, str(error))
            yield result
