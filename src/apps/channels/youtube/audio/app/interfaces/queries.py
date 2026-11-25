from typing import Protocol

from src.shared.media.results import MediaAsset


class IYouTubeAudio(Protocol):
    async def select(self, video_id: str) -> MediaAsset: ...
