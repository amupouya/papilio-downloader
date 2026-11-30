from collections.abc import AsyncGenerator
from contextlib import aclosing

from src.apps.channels.soundcloud.sets.app.interfaces.reads import (
    ISoundCloudSets,
)
from src.apps.channels.soundcloud.sets.domain.models.members import (
    SoundCloudUnavailable,
)
from src.apps.channels.soundcloud.shares.app.interfaces.reads import (
    ISoundCloudShares,
)
from src.apps.channels.soundcloud.tracks.app.interfaces.reads import (
    ISoundCloudTracks,
)
from src.apps.core.downloader.download.domain.errors import DownloadRouteError
from src.apps.core.downloader.download.domain.models.selections import (
    SelectedAsset,
    UnavailableAsset,
)
from src.apps.core.downloader.download.domain.routing import DownloadRouting
from src.apps.core.downloader.links.domain.enums.operations import (
    LinkOperation,
)
from src.apps.core.downloader.links.domain.models.events import LinkTarget
from src.apps.core.media.formats.domain.enums.format import OutputFormat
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
    ) -> AsyncGenerator[SelectedAsset | UnavailableAsset]:
        """Select one track, a complete ordered set or a shared recording."""
        identity = DownloadRouting.identity(target)
        match target.operation:
            case LinkOperation.TRACK:
                result = (
                    await self.tracks.track(target.owner, identity)
                    if target.owner is not None
                    else await self.tracks.from_url(target.url)
                )
                yield SelectedAsset(result.items[0])
                return
            case LinkOperation.SET:
                selected = (
                    self.sets.collection(target.owner, identity)
                    if target.owner is not None
                    else self.sets.from_url(target.url)
                )
            case LinkOperation.SHORT_LINK:
                selected = self.shares.short_link(identity)
            case _:
                raise DownloadRouteError("unsupported_download_operation")
        async with aclosing(selected) as items:
            async for item in items:
                match item:
                    case SoundCloudUnavailable(reason=reason):
                        yield UnavailableAsset(reason)
                    case _:
                        yield SelectedAsset(item)
