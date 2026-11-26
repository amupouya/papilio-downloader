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
from src.apps.core.downloader.links.domain.results.targets import LinkTarget
from src.shared.media.errors import MediaSourceError


class DownloadPipeline:
    def __init__(
        self,
        preparation: IDownloadPreparation,
        storage: IDownloadFileStorage,
    ) -> None:
        self.preparation = preparation
        self.storage = storage

    async def store(self, target: LinkTarget) -> AsyncGenerator[DownloadItem]:
        """Store the selected original assets in source order.

        Args:
            target: Resolved channel and operation returned by Links.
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
                if item.kind == "unavailable":
                    yield DownloadFailed(position, item.reason)
                    continue
                result = await self.storage.store(position, item)
                yield result
        if not position:
            raise MediaSourceError("empty_download_selection")
