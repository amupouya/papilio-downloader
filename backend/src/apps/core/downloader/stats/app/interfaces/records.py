from datetime import datetime
from typing import Protocol

from src.apps.core.downloader.handler.domain.enums.status import DownloadStatus
from src.apps.core.downloader.stats.domain.models.measurements import (
    DownloadMeasurements,
)


class IDownloadStatsRecorder(Protocol):
    async def record(
        self,
        download_id: int,
        observed_at: datetime,
        status: DownloadStatus,
        measurements: DownloadMeasurements,
    ) -> None: ...
