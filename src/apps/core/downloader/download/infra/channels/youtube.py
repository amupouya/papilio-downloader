from collections.abc import AsyncGenerator

from papilio.core.config import StorageConfig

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
)
from src.apps.core.downloader.download.domain.routing import DownloadRouting
from src.apps.core.downloader.links.domain.enums.operations import (
    LinkOperation,
)
from src.apps.core.downloader.links.domain.results.targets import LinkTarget
from src.shared.enums.channels import DownloadChannel
from src.shared.enums.media import MediaKind
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaAsset


class YouTubeDownloadSource:
    channel = DownloadChannel.YOUTUBE

    def __init__(
        self,
        catalogue: IVideoCatalogue,
        session: IYouTubeSession,
        storage: StorageConfig,
    ) -> None:
        self.catalogue = catalogue
        self.session = session
        self.storage = storage

    async def select(
        self, target: LinkTarget
    ) -> AsyncGenerator[SelectedAsset]:
        """Select an original MP4 using the optional registered session."""
        match target.operation:
            case LinkOperation.VIDEO:
                page = VideoPage.WATCH
            case LinkOperation.SHORTS:
                page = VideoPage.SHORTS
            case _:
                raise DownloadRouteError("unsupported_download_operation")
        request = VideoRequest(
            video_id=DownloadRouting.identity(target), max_height=4320
        )
        try:
            session = await self.session.read()
            source = await self.catalogue.select(
                request,
                page=page,
                max_bytes=self.storage.max_file_size,
                session=session,
            )
        except (CredentialError, VideoDownloadError) as error:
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
        )
        yield SelectedAsset(asset)
