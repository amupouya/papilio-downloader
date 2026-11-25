from collections.abc import AsyncGenerator
from contextlib import aclosing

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
from src.apps.core.downloader.download.domain.results.selections import (
    BorrowedFile,
    UnavailableAsset,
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

    async def store(self, target: LinkTarget) -> AsyncGenerator[DownloadItem]:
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
        position = 0
        async with aclosing(self.preparation.prepare(target)) as selection:
            async for item in selection:
                position += 1
                result: DownloadItem
                if isinstance(item, UnavailableAsset):
                    yield DownloadFailed(position, item.reason)
                    continue
                try:
                    if isinstance(item, BorrowedFile):
                        result = await self.storage.store_borrowed(
                            position, item
                        )
                    else:
                        async with self.media.open(item) as body:
                            result = await self.storage.store(
                                position, item, body
                            )
                except MediaSourceError as error:
                    result = DownloadFailed(position, str(error))
                yield result
        if not position:
            raise MediaSourceError("empty_download_selection")
