from typing import Protocol

from src.shared.media.results import MediaCollection


class ITikTokPhotos(Protocol):
    async def post(
        self, identity: str, *, owner: str | None = None
    ) -> MediaCollection: ...
