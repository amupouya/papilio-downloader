from typing import Protocol

from src.shared.media.results import MediaCollection


class IInstagramReels(Protocol):
    async def reel(self, shortcode: str) -> MediaCollection: ...

    async def shared_reel(self, code: str) -> MediaCollection: ...
