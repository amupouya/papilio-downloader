from typing import Protocol

from src.shared.media.results import MediaCollection


class IAudioCatalogue(Protocol):
    async def read(self, video_id: str) -> MediaCollection: ...
