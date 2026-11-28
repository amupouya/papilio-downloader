from collections.abc import AsyncGenerator

from papilio.core.config import StorageConfig
from pydantic import SecretStr

from src.apps.channels.youtube.audio.app.interfaces.queries import (
    IYouTubeAudio,
)
from src.apps.channels.youtube.playlists.app.interfaces.catalogues import (
    IYouTubePlaylists,
)
from src.apps.channels.youtube.videos.app.interfaces.downloads import (
    IVideoCatalogue,
)
from src.apps.channels.youtube.videos.domain.dtos.downloads import VideoRequest
from src.apps.channels.youtube.videos.domain.enums.pages import VideoPage
from src.apps.channels.youtube.videos.domain.errors import VideoDownloadError
from src.apps.core.downloader.credentials.app.interfaces.cookies import (
    IYouTubeSession,
)
from src.apps.core.downloader.credentials.domain.errors import CredentialError
from src.apps.core.downloader.download.domain.errors import DownloadRouteError
from src.apps.core.downloader.download.domain.results.selections import (
    SelectedAsset,
    UnavailableAsset,
)
from src.apps.core.downloader.download.domain.routing import DownloadRouting
from src.apps.core.downloader.links.domain.enums.operations import (
    LinkOperation,
)
from src.apps.core.downloader.links.domain.results.targets import LinkTarget
from src.apps.core.media.formats.domain.options import OutputFormat
from src.shared.enums.channels import DownloadChannel
from src.shared.enums.media import MediaKind
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaAsset


class YouTubeDownloadSource:
    channel = DownloadChannel.YOUTUBE

    def __init__(
        self,
        catalogue: IVideoCatalogue,
        playlists: IYouTubePlaylists,
        session: IYouTubeSession,
        storage: StorageConfig,
        audio: IYouTubeAudio,
    ) -> None:
        self.catalogue = catalogue
        self.playlists = playlists
        self.session = session
        self.storage = storage
        self.audio = audio

    async def select(
        self,
        target: LinkTarget,
        *,
        output_format: OutputFormat = OutputFormat.ORIGINAL,
    ) -> AsyncGenerator[SelectedAsset | UnavailableAsset]:
        """Select original MP4 files, preserving playlist positions."""
        identity = DownloadRouting.identity(target)
        try:
            session = await self.session.read()
        except CredentialError as error:
            raise MediaSourceError(str(error)) from None
        match target.operation:
            case LinkOperation.VIDEO:
                yield await self.video(
                    identity, VideoPage.WATCH, session, output_format
                )
            case LinkOperation.SHORTS:
                yield await self.video(
                    identity, VideoPage.SHORTS, session, output_format
                )
            case LinkOperation.PLAYLIST:
                members = await self.playlists.videos(
                    identity, seed=target.member_id, session=session
                )
                for member in members.items:
                    if member.video_id is None:
                        yield UnavailableAsset(
                            "youtube_playlist_item_unavailable"
                        )
                    else:
                        page = (
                            VideoPage.SHORTS
                            if member.is_short
                            else VideoPage.WATCH
                        )
                        try:
                            selected = await self.video(
                                member.video_id, page, session, output_format
                            )
                        except MediaSourceError as error:
                            yield UnavailableAsset(str(error))
                        else:
                            yield selected
                if members.has_more:
                    yield UnavailableAsset("youtube_mix_has_more")
            case _:
                raise DownloadRouteError("unsupported_download_operation")

    async def video(
        self,
        video_id: str,
        page: VideoPage,
        session: SecretStr | None,
        output_format: OutputFormat = OutputFormat.ORIGINAL,
    ) -> SelectedAsset:
        """Prefer a provider rendition matching the requested output."""
        asset = None
        if output_format.audio_only:
            try:
                asset = await self.audio.select(video_id, session=session)
            except MediaSourceError:
                pass
        if asset is None:
            asset = await self._original_video(
                video_id, page, session, output_format.height
            )
        return SelectedAsset(asset)

    async def _original_video(
        self,
        video_id: str,
        page: VideoPage,
        session: SecretStr | None,
        max_height: int | None,
    ) -> MediaAsset:
        cap = max_height or VideoRequest.MAX_HEIGHT
        try:
            source = await self.catalogue.select(
                VideoRequest(
                    video_id=video_id,
                    max_height=cap,
                    prefer_split=max_height is not None,
                ),
                page=page,
                max_bytes=self.storage.max_file_size,
                session=session,
            )
        except VideoDownloadError as error:
            raise MediaSourceError(str(error)) from None
        video = source.video
        asset = MediaAsset(
            url=source.url,
            kind=MediaKind.VIDEO,
            extension="mp4",
            title=video.title,
            size_bytes=source.size_bytes,
            duration_seconds=video.duration_seconds,
            user_agent=source.user_agent,
            artwork_url=video.artwork_url,
            metadata=video.metadata,
            audio_track=source.audio,
            native_resolutions=source.native_resolutions,
            has_audio=True,
        )
        return asset
