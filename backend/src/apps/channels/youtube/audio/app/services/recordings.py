from pydantic import SecretStr

from src.apps.channels.youtube.audio.app.interfaces.catalogues import (
    IAudioCatalogue,
)
from src.apps.channels.youtube.audio.domain.selection import (
    check_video_id,
    select_complete_audio,
)
from src.shared.media.results import MediaAsset


class YouTubeAudio:
    def __init__(self, catalogue: IAudioCatalogue) -> None:
        self.catalogue = catalogue

    async def select(
        self, video_id: str, *, session: SecretStr | None = None
    ) -> MediaAsset:
        """Select a complete original audio source for one YouTube video."""
        check_video_id(video_id)
        selected = await self.catalogue.read(video_id, session=session)
        return select_complete_audio(selected)
