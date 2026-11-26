from typing import Protocol

from src.shared.media.results import MediaCollection


class IHighlightsCatalogue(Protocol):
    async def read(
        self, highlight_id: str, media_id: str | None
    ) -> MediaCollection: ...
