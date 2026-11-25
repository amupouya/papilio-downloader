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

    async def select(self, video_id: str) -> MediaAsset:
        check_video_id(video_id)
        selected = await self.catalogue.read(video_id)
        return select_complete_audio(selected)
