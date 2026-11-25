from collections.abc import AsyncGenerator

from src.apps.channels.radiojavan.catalogue.app.interfaces.queries import (
    IRadioJavanRecordings,
)
from src.apps.channels.radiojavan.playlists.app.interfaces.queries import (
    IRadioJavanPlaylists,
)
from src.apps.channels.radiojavan.shares.app.interfaces.queries import (
    IRadioJavanShares,
)
from src.apps.core.downloader.download.domain.errors import DownloadRouteError
from src.apps.core.downloader.download.domain.routing import DownloadRouting
from src.apps.core.downloader.links.domain.enums.operations import (
    LinkOperation,
)
from src.apps.core.downloader.links.domain.results.targets import LinkTarget
from src.shared.enums.channels import DownloadChannel
from src.shared.media.results import MediaAsset, MediaCollection


class RadioJavanDownloadSource:
    channel = DownloadChannel.RADIOJAVAN

    def __init__(
        self,
        recordings: IRadioJavanRecordings,
        playlists: IRadioJavanPlaylists,
        shares: IRadioJavanShares,
    ) -> None:
        self.recordings = recordings
        self.playlists = playlists
        self.shares = shares

    async def select(self, target: LinkTarget) -> AsyncGenerator[MediaAsset]:
        """Select public original files from the specific Radio Javan route."""
        identity = DownloadRouting.identity(target)
        selected: MediaAsset | MediaCollection
        match target.operation:
            case LinkOperation.SONG:
                selected = await self.recordings.song(identity)
            case LinkOperation.VIDEO:
                selected = await self.recordings.video(identity)
            case LinkOperation.PODCAST:
                selected = await self.recordings.podcast(identity)
            case LinkOperation.PLAYLIST:
                selected = await self.playlists.playlist(identity)
            case LinkOperation.VIDEO_PLAYLIST:
                selected = await self.playlists.video_playlist(identity)
            case LinkOperation.SHORT_LINK:
                variant = target.short_variant
                if variant not in ("m", "v", "p"):
                    raise DownloadRouteError("invalid_download_short_variant")
                selected = await self.shares.short_link(
                    identity, variant=variant
                )
            case _:
                raise DownloadRouteError("unsupported_download_operation")
        if isinstance(selected, MediaCollection):
            for asset in selected.items:
                yield asset
        else:
            yield selected
