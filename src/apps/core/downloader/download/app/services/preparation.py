from collections.abc import AsyncGenerator
from contextlib import aclosing

from src.apps.core.downloader.download.app.interfaces.sources import (
    IDownloadSource,
)
from src.apps.core.downloader.download.domain.errors import DownloadRouteError
from src.apps.core.downloader.download.domain.results.selections import (
    DownloadMember,
    RedirectDownload,
)
from src.apps.core.downloader.download.domain.routing import DownloadRouting
from src.apps.core.downloader.links.app.interfaces.queries import ILinkQueries
from src.apps.core.downloader.links.domain.enums.operations import (
    LinkOperation,
)
from src.apps.core.downloader.links.domain.results.targets import LinkTarget


class DownloadPreparation:
    def __init__(
        self, sources: list[IDownloadSource], links: ILinkQueries
    ) -> None:
        self.sources = {source.channel: source for source in sources}
        self.links = links
        if len(self.sources) != len(sources):
            raise ValueError("Multiple download sources for the same channel")

    async def prepare(
        self, target: LinkTarget
    ) -> AsyncGenerator[DownloadMember]:
        """Select the original media using the resolved link's channel.

        Args:
            target: Final routing result from Links.
        Yields:
            Originals or known unavailable members in source order.
            A borrowed response is consumed before requesting the next member.
        Raises:
            DownloadRouteError: The target is not a supported download route.
            MediaSourceError: The selected source could not resolve the media.
        """
        visited: set[str] = set()
        for _ in range(6):
            DownloadRouting.check_operation(target.operation)
            source = self.sources.get(target.channel)
            if source is None:
                raise DownloadRouteError("download_channel_unavailable")
            if target.url in visited:
                raise DownloadRouteError("download_redirect_cycle")
            visited.add(target.url)
            redirect = None
            async with aclosing(source.select(target)) as selected:
                async for item in selected:
                    if isinstance(item, RedirectDownload):
                        redirect = item.url
                        break
                    yield item
            if redirect is None:
                return
            target = self.links.resolve(redirect)
            if target.operation is LinkOperation.REDIRECT:
                target = await self.links.follow(target)
        raise DownloadRouteError("download_redirect_limit")
