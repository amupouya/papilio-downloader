from typing import Protocol

from src.shared.media.results import MediaCollection


class ISoundCloudCatalogue(Protocol):
    async def read(self, url: str, *, extractor: str) -> MediaCollection:
        """Read declared source media through the named native extractor."""
        ...

    async def read_short(self, url: str) -> MediaCollection: ...
