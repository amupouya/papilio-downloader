from typing import Protocol

from src.shared.media.results import MediaCollection


class IStoriesCatalogue(Protocol):
    async def read(
        self, username: str, media_id: str | None
    ) -> MediaCollection: ...
