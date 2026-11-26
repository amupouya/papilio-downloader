from collections.abc import AsyncGenerator

from src.apps.channels.tiktok.videos.app.interfaces.queries import (
    ITikTokVideos,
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
from src.shared.enums.channels import DownloadChannel


class TikTokDownloadSource:
    channel = DownloadChannel.TIKTOK

    def __init__(self, videos: ITikTokVideos) -> None:
        self.videos = videos

    async def select(
        self, target: LinkTarget
    ) -> AsyncGenerator[SelectedAsset]:
        """Select an original TikTok video without rewriting its short host."""
        identity = DownloadRouting.identity(target)
        match target.operation:
            case LinkOperation.VIDEO:
                result = await self.videos.video(
                    DownloadRouting.owner(target), identity
                )
            case LinkOperation.VIDEO_SHARE:
                result = await self.videos.share(identity)
            case LinkOperation.SHORT_LINK:
                variant = target.short_variant
                if variant not in ("vm", "vt", "web"):
                    raise DownloadRouteError("invalid_download_short_variant")
                result = await self.videos.short_link(identity, host=variant)
            case _:
                raise DownloadRouteError("unsupported_download_operation")
        for asset in result.items:
            yield SelectedAsset(asset)
