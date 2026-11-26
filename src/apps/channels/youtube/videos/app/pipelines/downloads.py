from collections.abc import AsyncGenerator
from contextlib import AbstractAsyncContextManager, asynccontextmanager

from papilio.core.config import StorageConfig
from pydantic import SecretStr

from src.apps.channels.youtube.videos.app.interfaces.downloads import (
    IVideoCatalogue,
    IVideoTransfer,
)
from src.apps.channels.youtube.videos.domain.dtos.downloads import VideoRequest
from src.apps.channels.youtube.videos.domain.enums.pages import VideoPage
from src.apps.channels.youtube.videos.domain.results.downloads import (
    VideoDownload,
)


class VideoDownloads:
    def __init__(
        self,
        catalogue: IVideoCatalogue,
        transfer: IVideoTransfer,
        storage: StorageConfig,
    ) -> None:
        self.catalogue = catalogue
        self.transfer = transfer
        self.storage = storage

    def open_short(
        self, request: VideoRequest, *, session: SecretStr | None = None
    ) -> AbstractAsyncContextManager[VideoDownload]:
        """Use the shared download workflow for the canonical Shorts page."""
        return self.open(request, page=VideoPage.SHORTS, session=session)

    @asynccontextmanager
    async def open(
        self,
        request: VideoRequest,
        *,
        page: VideoPage = VideoPage.WATCH,
        session: SecretStr | None = None,
    ) -> AsyncGenerator[VideoDownload]:
        """Select one ready source and lend its stream to the caller.

        Args:
            request: YouTube video identity and maximum height.
            page: Canonical YouTube page to use for extraction.
            session: An explicit operator-selected YouTube cookie jar.
        Yields:
            The selected video's details and original MP4 bytes.
        """
        max_bytes = self.storage.max_file_size
        source = await self.catalogue.select(
            request, max_bytes=max_bytes, page=page, session=session
        )
        async with self.transfer.open(source, max_bytes=max_bytes) as download:
            yield download
