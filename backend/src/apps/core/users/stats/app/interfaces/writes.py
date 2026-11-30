"""Internal ingestion of positively confirmed delivery evidence."""

from typing import Protocol

from src.apps.core.users.stats.domain.models.events import ConfirmedDownload


class IConfirmedDownloads(Protocol):
    async def record(self, data: ConfirmedDownload) -> bool:
        """Return True for a new receipt or False for its exact replay."""
        ...
