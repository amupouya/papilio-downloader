from papilio.infra.db.repositories.backends.postgresql import PGRepository
from sqlalchemy import insert

from src.apps.core.downloader.stats.domain.dtos.series import (
    DownloadStatsRange,
)
from src.apps.core.downloader.stats.domain.models.db import DownloadStatModel
from src.apps.core.downloader.stats.domain.models.series import (
    DownloadStatsPoint,
    DownloadStatsTotals,
)
from src.apps.core.downloader.stats.domain.models.sources import (
    DownloadSourceStats,
)

from ....domain.dtos.sources import DownloadSourceRange
from ..sql.reports import DownloadStatsSQL
from ..tables import DownloadStatTable


class DownloadStatRepository(PGRepository[DownloadStatModel]):
    table = DownloadStatTable

    async def record(self, row: DownloadStatModel) -> None:
        """Insert one measurement in the job's completion transaction."""
        stmt = insert(self.table).values(row.to_row())
        await self.uow.execute(stmt)

    async def series(
        self, query: DownloadStatsRange
    ) -> tuple[DownloadStatsPoint, ...]:
        """Read one bounded aggregate without opening individual jobs."""
        result = await self.uow.execute(DownloadStatsSQL.series(query))
        rows = result.tuples()
        return tuple(
            DownloadStatsPoint(
                bucket, channel, stored, partial, failed, int(files), int(size)
            )
            for bucket, channel, stored, partial, failed, files, size in rows
        )

    async def sources(
        self, query: DownloadSourceRange
    ) -> tuple[DownloadSourceStats, ...]:
        """Read ranked source totals from one bounded PostgreSQL query."""
        result = await self.uow.execute(DownloadStatsSQL.sources(query))
        return tuple(
            DownloadSourceStats(
                source,
                DownloadStatsTotals(
                    stored + partial + failed,
                    stored,
                    partial,
                    failed,
                    int(files),
                    int(size),
                ),
            )
            for source, stored, partial, failed, files, size in result.tuples()
        )
