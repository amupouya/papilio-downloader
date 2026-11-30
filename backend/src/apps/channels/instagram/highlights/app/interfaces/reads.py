from typing import Protocol

from src.shared.media.results import MediaCollection


class IInstagramHighlights(Protocol):
    async def highlight(
        self, highlight_id: str, media_id: str | None = None
    ) -> MediaCollection: ...
