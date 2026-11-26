from typing import Protocol

from src.shared.media.results import MediaCollection


class IXSpaces(Protocol):
    async def replay(self, space_id: str) -> MediaCollection: ...
