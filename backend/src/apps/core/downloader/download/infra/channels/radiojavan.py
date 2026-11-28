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

    async def select(
        self,
        target: LinkTarget,
        *,
        output_format: OutputFormat = OutputFormat.ORIGINAL,
    ) -> AsyncGenerator[SelectedAsset]:
        """Select public original files from the specific Radio Javan route."""
        identity = DownloadRouting.identity(target)
        match target.operation:
            case LinkOperation.SONG:
                assets = (await self.recordings.song(identity),)
            case LinkOperation.VIDEO:
                assets = (await self.recordings.video(identity),)
            case LinkOperation.PODCAST:
                assets = (await self.recordings.podcast(identity),)
            case LinkOperation.PLAYLIST:
                selected = await self.playlists.playlist(identity)
                assets = selected.items
            case LinkOperation.VIDEO_PLAYLIST:
                selected = await self.playlists.video_playlist(identity)
                assets = selected.items
            case LinkOperation.SHORT_LINK:
                variant = target.short_variant
                if variant not in ("m", "v", "p"):
                    raise DownloadRouteError("invalid_download_short_variant")
                selected = await self.shares.short_link(
                    identity, variant=variant
                )
                assets = selected.items
            case _:
                raise DownloadRouteError("unsupported_download_operation")
        for asset in assets:
            yield SelectedAsset(asset)
