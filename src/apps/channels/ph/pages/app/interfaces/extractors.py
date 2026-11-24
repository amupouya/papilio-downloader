from typing import Protocol

from src.apps.channels.ph.pages.domain.results.media import PageMedia


class IPageExtractor(Protocol):
    async def extract(self, url: str) -> tuple[PageMedia, ...]:
        """Extract declared media references from a public page."""
        ...
