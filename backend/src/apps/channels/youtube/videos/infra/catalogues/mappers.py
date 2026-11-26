from urllib.parse import urlsplit

from src.apps.channels.youtube.videos.domain.dtos.downloads import VideoRequest
from src.apps.channels.youtube.videos.domain.errors import VideoDownloadError
from src.apps.channels.youtube.videos.domain.results.downloads import (
    VideoDetails,
    VideoSource,
)
from src.apps.channels.youtube.videos.infra.catalogues.schemas import (
    ReadyVideo,
)
from src.shared.infra.media.mappers import MediaSourceMapper
from src.shared.infra.media.schemas import ExtractedFacts


class YouTubeSourceMapper:
    @staticmethod
    def source(
        data: dict[str, object], requested: VideoRequest
    ) -> VideoSource:
        """Map a valid selected provider response to a source for transfer."""
        try:
            source = ReadyVideo.model_validate(data)
            facts = ExtractedFacts.model_validate(data)
            destination = urlsplit(source.url)
        except ValueError:
            raise VideoDownloadError("invalid_youtube_source") from None
        host = destination.hostname or ""
        if (
            source.id != requested.video_id
            or source.height > requested.max_height
            or source.live_status in {"is_live", "is_upcoming", "post_live"}
            or source.has_drm
            or not source.vcodec.startswith("avc1")
            or not source.acodec.startswith("mp4a")
            or destination.scheme != "https"
            or not (
                host == "googlevideo.com" or host.endswith(".googlevideo.com")
            )
        ):
            raise VideoDownloadError("invalid_youtube_source")
        details = VideoDetails(
            source.id,
            source.title,
            source.height,
            source.duration,
            MediaSourceMapper.facts(facts),
            MediaSourceMapper.artwork(
                source.thumbnail, ("ytimg.com", "googleusercontent.com")
            ),
        )
        return VideoSource(
            details,
            source.url,
            source.filesize,
            source.http_headers.get("User-Agent"),
        )
