"""Internal ingestion of positively confirmed delivery evidence."""

from typing import Protocol

from ...domain.dtos.downloads import ConfirmedDownload


class IConfirmedDownloads(Protocol):
    async def record(self, data: ConfirmedDownload) -> bool:
        """Return True for a new receipt or False for its exact replay."""
        ...
