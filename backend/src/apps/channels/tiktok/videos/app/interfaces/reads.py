from typing import Protocol

from src.shared.media.results import MediaCollection


class ITikTokVideos(Protocol):
    async def video(
        self, username: str, video_id: str, *, max_height: int | None = None
    ) -> MediaCollection: ...

    async def share(
        self, video_id: str, *, max_height: int | None = None
    ) -> MediaCollection: ...
