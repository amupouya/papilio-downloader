from typing import Protocol

from src.shared.media.results import MediaCollection


class IXPostCatalogue(Protocol):
    async def read(self, post_id: str) -> MediaCollection:
        """Read the complete collection from a provider post ID."""
        ...
