from src.apps.core.downloader.download.app.interfaces.sources import (
    IDownloadSource,
)
from src.apps.core.downloader.download.domain.errors import DownloadRouteError
from src.apps.core.downloader.download.domain.routing import DownloadRouting
from src.apps.core.downloader.links.domain.results.targets import LinkTarget
from src.shared.media.results import MediaCollection


class DownloadPreparation:
    def __init__(self, sources: list[IDownloadSource]) -> None:
        self.sources = {source.channel: source for source in sources}
        if len(self.sources) != len(sources):
            raise ValueError("Multiple download sources for the same channel")

    async def prepare(self, target: LinkTarget) -> MediaCollection:
        """Select the original media using the resolved link's channel.

        Args:
            target: Final routing result from Links.
        Returns:
            The source's selected media in source order.
        Raises:
            DownloadRouteError: The target is not a supported download route.
            MediaSourceError: The selected source could not resolve the media.
        """
        DownloadRouting.check_operation(target.operation)
        source = self.sources.get(target.channel)
        if source is None:
            raise DownloadRouteError("download_channel_unavailable")
        selection = await source.select(target)
        return selection
