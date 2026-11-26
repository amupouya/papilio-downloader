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
from src.apps.core.downloader.links.app.interfaces.queries import ILinkQueries
from src.shared.media.errors import MediaSourceError


class DownloadPipeline:
    def __init__(
        self,
        links: ILinkQueries,
        preparation: IDownloadPreparation,
        storage: IDownloadFileStorage,
    ) -> None:
        self.links = links
        self.preparation = preparation
        self.storage = storage

    async def store(self, url: str) -> AsyncGenerator[DownloadItem]:
        """Resolve, select and store the originals in source order.

        Args:
            url: Input link, possibly using an opaque short link.
        Yields:
            Each committed file or a definite source failure at its position.
        Raises:
            LinkError: The input or one of its redirects is invalid.
            DownloadRouteError: No channel handles the resolved operation.
            MediaSourceError: The source selection is unavailable or empty.
            Exception: An infrastructure or storage failure aborted the run.
        """
        target = await self.links.resolve_final(url)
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
