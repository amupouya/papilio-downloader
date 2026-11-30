from datetime import timedelta

from papilio.errors.exceptions import ValidationException

from src.apps.core.downloader.stats.app.interfaces.repositories import (
    IDownloadStatRepository,
)
from src.apps.core.downloader.stats.domain.dtos.series import (
    DownloadStatsRange,
)
from src.apps.core.downloader.stats.domain.enums.bucket import StatsBucket
from src.apps.core.downloader.stats.domain.models.series import (
    DownloadStatsReport,
    DownloadStatsTotals,
)


class DownloadStatsReaderService:
    def __init__(self, records: IDownloadStatRepository) -> None:
        self.records = records

    async def series(self, query: DownloadStatsRange) -> DownloadStatsReport:
        """Read measured terminal outcomes in a half-open time range.

        Args:
            query: Aware start and end, bucket size, and optional source.
        Returns:
            Observed UTC buckets and totals for the same records.
        Raises:
            ValidationException: Range is reversed, empty, or too wide.
        """
        duration = query.to_at - query.from_at
        limit = timedelta(days=7 if query.bucket is StatsBucket.HOUR else 90)
        if not timedelta(0) < duration <= limit:
            raise ValidationException(
                "Choose a positive range within the selected bucket's limit",
                "download_stats_range_invalid",
                ["to_at"],
            )
        points = await self.records.series(query)
        stored = sum(point.stored_jobs for point in points)
        partial = sum(point.partial_jobs for point in points)
        failed = sum(point.failed_jobs for point in points)
        totals = DownloadStatsTotals(
            jobs=stored + partial + failed,
            stored_jobs=stored,
            partial_jobs=partial,
            failed_jobs=failed,
            stored_files=sum(point.stored_files for point in points),
            stored_bytes=sum(point.stored_bytes for point in points),
        )
        return DownloadStatsReport(points, totals)
