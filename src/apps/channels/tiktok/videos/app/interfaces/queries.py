from typing import Literal, Protocol

from src.shared.media.results import MediaCollection


class ITikTokVideos(Protocol):
    async def video(self, username: str, video_id: str) -> MediaCollection: ...

    async def share(self, video_id: str) -> MediaCollection: ...

    async def short_link(
        self, code: str, *, host: Literal["vm", "vt", "web"] = "vm"
    ) -> MediaCollection: ...
