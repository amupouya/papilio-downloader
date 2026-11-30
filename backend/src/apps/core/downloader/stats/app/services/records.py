from datetime import datetime

from src.apps.core.downloader.handler.domain.enums.status import DownloadStatus
from src.apps.core.downloader.stats.app.interfaces.repositories import (
    IDownloadStatRepository,
)
from src.apps.core.downloader.stats.domain.models.db import DownloadStatModel
from src.apps.core.downloader.stats.domain.models.measurements import (
    DownloadMeasurements,
)


class DownloadStatsRecorder:
    def __init__(self, records: IDownloadStatRepository) -> None:
        self.records = records

    async def record(
        self,
        download_id: int,
        observed_at: datetime,
        status: DownloadStatus,
        measurements: DownloadMeasurements,
    ) -> None:
        """Record observed files and bytes for an accepted terminal transition.

        Args:
            download_id: Identity of the job whose update just succeeded.
            observed_at: PostgreSQL time of that update.
            status: Worker-confirmed terminal outcome.
            measurements: Final source and committed file counts in bytes.
        Returns:
            None. Both writes commit or roll back with the outer job operation.
        """
        await self.records.record(
            DownloadStatModel(
                download_id=download_id,
                observed_at=observed_at,
                channel=measurements.channel,
                status=status,
                stored_files=measurements.stored_files,
                stored_bytes=measurements.stored_bytes,
            )
        )
