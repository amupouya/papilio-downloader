from pydantic import SecretStr

from src.apps.channels.youtube.videos.domain.dtos.downloads import VideoRequest
from src.apps.channels.youtube.videos.domain.enums.pages import VideoPage
from src.apps.channels.youtube.videos.domain.errors import VideoDownloadError
from src.apps.channels.youtube.videos.domain.results.downloads import (
    VideoSource,
)
from src.apps.channels.youtube.videos.infra.catalogues.mappers import (
    YouTubeSourceMapper,
)
from src.apps.channels.youtube.videos.infra.catalogues.requests import (
    YouTubeExtraction,
)
from src.shared.infra.extraction.errors import ExtractionError
from src.shared.infra.ytdlp.client import YTDLP


class YouTubeCatalogue:
    def __init__(self, extractor: YTDLP) -> None:
        self.extractor = extractor

    async def select(
        self,
        request: VideoRequest,
        *,
        max_bytes: int,
        page: VideoPage = VideoPage.WATCH,
        session: SecretStr | None = None,
    ) -> VideoSource:
        """Read one ready YouTube file within the selected quality and size.

        Args:
            request: One video identity and maximum quality height.
            max_bytes: Maximum original file size in bytes.
            page: Canonical YouTube page to use for extraction.
            session: Explicit operator-selected cookies, if present.
        Returns:
            The selected source and its public video metadata.
        Raises:
            VideoDownloadError: A compatible source could not be selected.
        """
        selection = YouTubeExtraction.ready_mp4(
            request, max_bytes, page=page, session=session
        )
        try:
            raw = await self.extractor.extract(selection)
        except ExtractionError as error:
            raise VideoDownloadError(str(error)) from None
        return YouTubeSourceMapper.source(raw, request, max_bytes=max_bytes)
