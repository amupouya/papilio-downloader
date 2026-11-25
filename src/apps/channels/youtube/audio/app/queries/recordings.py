import re

from src.apps.channels.youtube.audio.app.interfaces.catalogues import (
    IAudioCatalogue,
)
from src.shared.enums.media import MediaKind
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaAsset


class YouTubeAudio:
    def __init__(self, catalogue: IAudioCatalogue) -> None:
        self.catalogue = catalogue

    async def select(self, video_id: str) -> MediaAsset:
        if not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
            raise MediaSourceError("invalid_source_identity")
        selected = await self.catalogue.read(video_id)
        if (
            len(selected.items) != 1
            or selected.items[0].kind is not MediaKind.AUDIO
        ):
            raise MediaSourceError("no_complete_youtube_audio")
        return selected.items[0]
