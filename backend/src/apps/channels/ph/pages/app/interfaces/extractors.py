from typing import Protocol

from src.apps.channels.ph.pages.domain.results.media import (
    PageMedia,
    PageReadFailure,
)


class IPageExtractor(Protocol):
    async def extract(
        self, url: str
    ) -> tuple[PageMedia, ...] | PageReadFailure:
        """Read media references, an empty page, or a page failure."""
        ...
