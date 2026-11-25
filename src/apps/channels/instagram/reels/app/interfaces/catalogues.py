from typing import Protocol

from src.shared.media.results import MediaCollection


class IReelsCatalogue(Protocol):
    async def read(self, path: str, code: str) -> MediaCollection: ...
