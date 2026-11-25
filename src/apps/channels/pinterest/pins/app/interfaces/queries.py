from typing import Protocol

from src.shared.media.results import MediaCollection


class IPinterestPins(Protocol):
    async def pin(self, pin_id: str) -> MediaCollection: ...

    async def short_link(self, code: str) -> MediaCollection: ...
