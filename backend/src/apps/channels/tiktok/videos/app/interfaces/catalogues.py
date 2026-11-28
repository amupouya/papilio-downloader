from typing import Protocol

from src.shared.media.results import MediaCollection


class ITikTokCatalogue(Protocol):
    async def read(
        self, url: str, *, extractor: str, max_height: int | None = None
    ) -> MediaCollection:
        """Read declared source media through the named native extractor."""
        ...
