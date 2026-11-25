from typing import Protocol

from src.shared.media.results import MediaCollection


class ISoundCloudShares(Protocol):
    async def short_link(self, code: str) -> MediaCollection: ...
