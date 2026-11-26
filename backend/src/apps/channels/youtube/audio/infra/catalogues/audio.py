from pydantic import SecretStr

from src.shared.infra.media.catalogues import NativeCatalogue
from src.shared.infra.ytdlp.headers import YOUTUBE_PLAYER_HEADERS
from src.shared.infra.ytdlp.schemas import ExtractionRequest
from src.shared.media.results import MediaCollection


class YouTubeAudioCatalogue:
    def __init__(self, catalogue: NativeCatalogue) -> None:
        self.catalogue = catalogue

    async def read(
        self, video_id: str, *, session: SecretStr | None = None
    ) -> MediaCollection:
        """Read the best complete audio over HTTPS for one video."""
        result = await self.catalogue.read(
            ExtractionRequest(
                url=f"https://www.youtube.com/watch?v={video_id}",
                extractor="Youtube",
                hosts=("youtube.com", "youtubei.googleapis.com"),
                format="bestaudio[protocol=https]",
                provider_headers=YOUTUBE_PLAYER_HEADERS,
                youtube_session=session,
            ),
            media_hosts=("googlevideo.com", "ytimg.com"),
        )
        return result
