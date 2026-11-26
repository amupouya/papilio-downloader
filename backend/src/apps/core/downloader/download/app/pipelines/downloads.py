from collections.abc import AsyncGenerator
from contextlib import aclosing
from dataclasses import replace

from src.apps.core.downloader.download.app.interfaces.preparation import (
    IDownloadPreparation,
)
from src.apps.core.downloader.download.app.interfaces.storage import (
    IDownloadTransfer,
)
from src.apps.core.downloader.download.domain.results.files import DownloadItem
from src.apps.core.downloader.links.app.interfaces.queries import ILinkQueries
from src.shared.media.errors import MediaSourceError


class DownloadPipeline:
    def __init__(
        self,
        links: ILinkQueries,
        preparation: IDownloadPreparation,
        transfer: IDownloadTransfer,
    ) -> None:
        self.links = links
        self.preparation = preparation
        self.transfer = transfer

    async def store(
        self,
        url: str,
        *,
        download_id: int | None = None,
    ) -> AsyncGenerator[DownloadItem]:
        """Resolve, select and store the originals in source order.

        Args:
            url: Input link, possibly using an opaque short link.
            download_id: Owning job when a queued upload is needed.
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
                result = await self.transfer.store(
                    position, item, download_id=download_id
                )
                if result.kind == "stored":
                    result = replace(result, channel=target.channel)
                yield result
        if not position:
            raise MediaSourceError("empty_download_selection")
