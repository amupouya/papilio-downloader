from asyncio import Task, create_task, gather
from collections import deque
from collections.abc import AsyncGenerator
from contextlib import aclosing

from src.apps.core.downloader.download.app.interfaces.preparation import (
    IDownloadPreparation,
)
from src.apps.core.downloader.download.app.interfaces.storage import (
    IDownloadFileStorage,
)
from src.apps.core.downloader.download.domain.errors import DownloadRouteError
from src.apps.core.downloader.download.domain.results.files import (
    DownloadFailed,
    DownloadItem,
)
from src.apps.core.downloader.links.app.interfaces.queries import ILinkQueries
from src.apps.core.downloader.links.domain.errors import LinkError
from src.shared.media.errors import MediaSourceError


class DownloadPipeline:
    _MAX_PARALLEL_ASSETS = 4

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
        pending: deque[Task[DownloadItem]] = deque()
        position = 0
        try:
            async with aclosing(self.preparation.prepare(target)) as selection:
                async for item in selection:
                    position += 1
                    if item.kind == "asset":
                        pending.append(
                            create_task(self.storage.store(position, item))
                        )
                        if len(pending) == self._MAX_PARALLEL_ASSETS:
                            yield await pending.popleft()
                        continue

                    # Borrowed bodies must be consumed before selecting again.
                    async for result in self._drain(pending):
                        yield result
                    if item.kind == "borrowed":
                        yield await self.storage.store(position, item)
                    else:
                        yield DownloadFailed(position, item.reason)
            async for result in self._drain(pending):
                yield result
        except (DownloadRouteError, LinkError, MediaSourceError):
            async for result in self._drain(pending):
                yield result
            raise
        finally:
            for task in pending:
                task.cancel()
            if pending:
                await gather(*pending, return_exceptions=True)
        if not position:
            raise MediaSourceError("empty_download_selection")

    @staticmethod
    async def _drain(
        pending: deque[Task[DownloadItem]],
    ) -> AsyncGenerator[DownloadItem]:
        while pending:
            yield await pending.popleft()
