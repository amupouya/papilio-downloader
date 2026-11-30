from collections.abc import AsyncGenerator
from contextlib import aclosing

from src.apps.core.downloader.download.app.interfaces.sources import (
    IDownloadSource,
)
from src.apps.core.downloader.download.domain.errors import DownloadRouteError
from src.apps.core.downloader.download.domain.models.selections import (
    DownloadMember,
)
from src.apps.core.downloader.download.domain.routing import DownloadRouting
from src.apps.core.downloader.links.app.interfaces.links import (
    ILinkInspectionService,
)
from src.apps.core.downloader.links.domain.models.events import LinkTarget
from src.apps.core.media.formats.domain.enums.format import OutputFormat
from src.settings.config import DownloadRoutingConfig


class DownloadPreparation:
    def __init__(
        self,
        sources: list[IDownloadSource],
        links: ILinkInspectionService,
        routing: DownloadRoutingConfig,
    ) -> None:
        self.sources = {source.channel: source for source in sources}
        self.links = links
        self.routing = routing
        if len(self.sources) != len(sources):
            raise ValueError("Multiple download sources for the same channel")

    async def prepare(
        self,
        target: LinkTarget,
        *,
        output_format: OutputFormat = OutputFormat.ORIGINAL,
    ) -> AsyncGenerator[DownloadMember]:
        """Select the original media using the resolved link's channel.

        Args:
            target: Final routing result from Links.
            output_format: The immutable requested output choice.
        Yields:
            Originals or known unavailable members in source order.
            A borrowed response is consumed before requesting the next member.
        Raises:
            DownloadRouteError: The target is not a supported download route.
            MediaSourceError: The selected source could not resolve the media.
        """
        visited: set[str] = set()
        for redirects_followed in range(self.routing.source_redirects + 1):
            DownloadRouting.check_operation(target.operation)
            source = self.sources.get(target.channel)
            if source is None:
                raise DownloadRouteError("download_channel_unavailable")
            if target.url in visited:
                raise DownloadRouteError("download_redirect_cycle")
            visited.add(target.url)
            redirect = None
            stream = source.select(target, output_format=output_format)
            async with aclosing(stream) as selected:
                async for item in selected:
                    if item.kind == "redirect":
                        redirect = item.url
                        break
                    yield item
            if redirect is None:
                return
            if redirects_followed == self.routing.source_redirects:
                break
            target = await self.links.resolve_final(redirect)
        raise DownloadRouteError("download_redirect_limit")
