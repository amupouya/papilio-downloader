from pydantic import SecretStr

from src.apps.channels.youtube.videos.domain.dtos.downloads import VideoRequest
from src.apps.channels.youtube.videos.domain.enums.pages import VideoPage
from src.shared.infra.ytdlp.headers import YOUTUBE_PLAYER_HEADERS
from src.shared.infra.ytdlp.schemas import ExtractionRequest


class YouTubeExtraction:
    @staticmethod
    def ready_mp4(
        request: VideoRequest,
        max_bytes: int,
        *,
        page: VideoPage,
        session: SecretStr | None = None,
    ) -> ExtractionRequest:
        """Build the native selection for one complete ready MP4."""
        path = (
            f"/shorts/{request.video_id}"
            if page is VideoPage.SHORTS
            else f"/watch?v={request.video_id}"
        )
        return ExtractionRequest(
            url=f"https://www.youtube.com{path}",
            extractor="Youtube",
            hosts=("youtube.com", "youtubei.googleapis.com"),
            format_sort=("res", "br"),
            provider_headers=YOUTUBE_PLAYER_HEADERS,
            youtube_session=session,
            format=(
                "best[ext=mp4][protocol=https][vcodec^=avc1][acodec^=mp4a]"
                f"[height<={request.max_height}][filesize<=?{max_bytes}]"
            ),
        )
