from typing import Protocol

from src.shared.media.results import MediaCollection


class IInstagramCatalogue(Protocol):
    async def read(self, url: str) -> MediaCollection:
        """Read the complete collection from a provider URL."""
        ...
