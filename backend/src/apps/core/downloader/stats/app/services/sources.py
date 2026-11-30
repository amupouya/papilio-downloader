from datetime import timedelta

from papilio.errors.exceptions import ValidationException

from src.apps.core.downloader.stats.app.interfaces.repositories import (
    IDownloadStatRepository,
)
from src.apps.core.downloader.stats.domain.models.sources import (
    DownloadSourceStats,
)

from ...domain.dtos.sources import DownloadSourceRange


class DownloadSourceStatsReaderService:
    def __init__(self, records: IDownloadStatRepository) -> None:
        self.records = records

    async def sources(
        self, query: DownloadSourceRange
    ) -> tuple[DownloadSourceStats, ...]:
        """Read job and file totals ranked by source.

        Args:
            query: A half-open range and optional exact source filter.
        Returns:
            Ranked sources with measurements, including unresolved sources.
        Raises:
            ValidationException: The range is empty, reversed or too wide.
        """
        duration = query.to_at - query.from_at
        if not timedelta(0) < duration <= query.range_limit:
            raise ValidationException(
                "Choose a positive range within the source report limit",
                "download_stats_range_invalid",
                ["to_at"],
            )
        sources = await self.records.sources(query)
        return sources
