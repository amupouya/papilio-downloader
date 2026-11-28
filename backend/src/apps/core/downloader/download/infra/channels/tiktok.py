from collections.abc import AsyncGenerator

from src.apps.channels.tiktok.photos.app.interfaces.queries import (
    ITikTokPhotos,
)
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
from src.apps.core.media.formats.domain.options import OutputFormat
from src.shared.enums.channels import DownloadChannel
from src.shared.media.errors import MediaSourceError


class TikTokDownloadSource:
    channel = DownloadChannel.TIKTOK

    def __init__(self, videos: ITikTokVideos, photos: ITikTokPhotos) -> None:
        self.videos = videos
        self.photos = photos

    async def select(
        self,
        target: LinkTarget,
        *,
        output_format: OutputFormat = OutputFormat.ORIGINAL,
    ) -> AsyncGenerator[SelectedAsset]:
        """Select one original video or a complete photo post."""
        identity = DownloadRouting.identity(target)
        max_height = output_format.height
        try:
            match target.operation:
                case LinkOperation.VIDEO:
                    result = await self.videos.video(
                        DownloadRouting.owner(target),
                        identity,
                        max_height=max_height,
                    )
                case LinkOperation.VIDEO_SHARE:
                    result = await self.videos.share(
                        identity, max_height=max_height
                    )
                case LinkOperation.PHOTO:
                    result = await self.photos.post(target.url)
                case LinkOperation.SHORT_LINK:
                    variant = target.short_variant
                    if variant not in ("vm", "vt", "web"):
                        raise DownloadRouteError(
                            "invalid_download_short_variant"
                        )
                    result = await self.videos.short_link(
                        identity,
                        host=variant,
                        max_height=max_height,
                    )
                case _:
                    raise DownloadRouteError("unsupported_download_operation")
        except MediaSourceError as video_error:
            if target.operation is LinkOperation.PHOTO:
                raise
            try:
                result = await self.photos.post(target.url)
            except MediaSourceError:
                raise video_error from None
        for asset in result.items:
            yield SelectedAsset(asset)
