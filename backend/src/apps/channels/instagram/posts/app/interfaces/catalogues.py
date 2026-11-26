from typing import Protocol

from src.shared.media.results import MediaCollection


class IPostsCatalogue(Protocol):
    async def read(self, path: str, code: str) -> MediaCollection: ...
