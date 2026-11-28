from papilio.infra.db.repositories.backends.postgresql import PGRepository
from sqlalchemy import insert

from ....domain.dtos.series import DownloadStatsRange
from ....domain.models.records import DownloadStatModel
from ....domain.results.series import DownloadStatsPoint
from ..sql.series import DownloadStatsSQL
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
