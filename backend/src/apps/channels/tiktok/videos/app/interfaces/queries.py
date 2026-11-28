from typing import Protocol

from src.apps.channels.tiktok.videos.domain.selection import ShortLinkHost
from src.shared.media.results import MediaCollection


class ITikTokVideos(Protocol):
    async def video(
        self, username: str, video_id: str, *, max_height: int | None = None
    ) -> MediaCollection: ...

    async def share(
        self, video_id: str, *, max_height: int | None = None
    ) -> MediaCollection: ...

    async def short_link(
        self,
        code: str,
        *,
        host: ShortLinkHost = "vm",
        max_height: int | None = None,
    ) -> MediaCollection: ...
