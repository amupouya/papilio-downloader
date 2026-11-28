from collections.abc import AsyncGenerator

from src.apps.channels.soundcloud.sets.app.interfaces.queries import (
    ISoundCloudSets,
)
from src.apps.channels.soundcloud.shares.app.interfaces.queries import (
    ISoundCloudShares,
)
from src.apps.channels.soundcloud.tracks.app.interfaces.queries import (
    ISoundCloudTracks,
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


class SoundCloudDownloadSource:
    channel = DownloadChannel.SOUNDCLOUD

    def __init__(
        self,
        tracks: ISoundCloudTracks,
        sets: ISoundCloudSets,
        shares: ISoundCloudShares,
    ) -> None:
        self.tracks = tracks
        self.sets = sets
        self.shares = shares

    async def select(
        self,
        target: LinkTarget,
        *,
        output_format: OutputFormat = OutputFormat.ORIGINAL,
    ) -> AsyncGenerator[SelectedAsset]:
        """Select one track, a complete ordered set or a shared recording."""
        identity = DownloadRouting.identity(target)
        match target.operation:
            case LinkOperation.TRACK:
                result = await self.tracks.track(
                    DownloadRouting.owner(target), identity
                )
            case LinkOperation.SET:
                result = await self.sets.collection(
                    DownloadRouting.owner(target), identity
                )
            case LinkOperation.SHORT_LINK:
                result = await self.shares.short_link(identity)
            case _:
                raise DownloadRouteError("unsupported_download_operation")
        for asset in result.items:
            yield SelectedAsset(asset)
