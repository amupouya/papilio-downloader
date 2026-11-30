from collections.abc import AsyncGenerator

from src.apps.channels.spotify.catalogue.app.interfaces.downloads import (
    ISpotifyDownloads,
)
from src.apps.channels.spotify.tracks.app.interfaces.matching import (
    ISpotifyMatching,
)
from src.apps.channels.spotify.tracks.app.interfaces.reads import (
    ISpotifyTracks,
)
from src.apps.core.downloader.credentials.app.interfaces.cookies import (
    IYouTubeSession,
)
from src.apps.core.downloader.credentials.domain.errors import CredentialError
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
from src.shared.media.errors import MediaSourceError


class SpotifyDownloadSource:
    channel = DownloadChannel.SPOTIFY

    def __init__(
        self,
        tracks: ISpotifyTracks,
        matching: ISpotifyMatching,
        downloads: ISpotifyDownloads,
        session: IYouTubeSession,
    ) -> None:
        self.tracks = tracks
        self.matching = matching
        self.downloads = downloads
        self.session = session

    async def select(
        self,
        target: LinkTarget,
        *,
        output_format: OutputFormat = OutputFormat.ORIGINAL,
    ) -> AsyncGenerator[SelectedAsset | UnavailableAsset]:
        """Yield complete matched recordings one at a time in source order."""
        identity = DownloadRouting.identity(target)
        try:
            session = await self.session.read()
        except CredentialError as error:
            raise MediaSourceError(str(error)) from None
        match target.operation:
            case LinkOperation.TRACK:
                track = await self.tracks.track(identity)
                match = await self.matching.match(
                    track, youtube_session=session
                )
                yield SelectedAsset(match.audio)
                return
            case LinkOperation.ALBUM:
                collection = self.downloads.album(
                    identity, youtube_session=session
                )
            case LinkOperation.PLAYLIST:
                collection = self.downloads.playlist(
                    identity, youtube_session=session
                )
            case _:
                raise DownloadRouteError("unsupported_download_operation")
        async for result in collection:
            if result.kind == "unavailable":
                yield UnavailableAsset(result.reason)
            else:
                yield SelectedAsset(result.audio)
