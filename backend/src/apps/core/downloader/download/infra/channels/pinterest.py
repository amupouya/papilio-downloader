from collections.abc import AsyncGenerator

from src.apps.channels.pinterest.pins.app.interfaces.queries import (
    IPinterestPins,
)
from src.apps.core.downloader.download.domain.errors import DownloadRouteError
from src.apps.core.downloader.download.domain.results.selections import (
    SelectedAsset,
)
from src.apps.core.downloader.download.domain.routing import DownloadRouting
from src.apps.core.downloader.links.domain.enums.operations import (
    LinkOperation,
)
from src.apps.core.downloader.links.domain.results.targets import LinkTarget
from src.apps.core.media.formats.domain.options import OutputFormat
from src.shared.enums.channels import DownloadChannel


class PinterestDownloadSource:
    channel = DownloadChannel.PINTEREST

    def __init__(self, pins: IPinterestPins) -> None:
        self.pins = pins

    async def select(
        self,
        target: LinkTarget,
        *,
        output_format: OutputFormat = OutputFormat.ORIGINAL,
    ) -> AsyncGenerator[SelectedAsset]:
        """Select a pin's original files from its ID or its short code."""
        identity = DownloadRouting.identity(target)
        match target.operation:
            case LinkOperation.PIN:
                result = await self.pins.pin(identity)
            case LinkOperation.SHORT_LINK:
                result = await self.pins.short_link(identity)
            case _:
                raise DownloadRouteError("unsupported_download_operation")
        for asset in result.items:
            yield SelectedAsset(asset)
