from datetime import datetime
from typing import Protocol

from src.apps.core.downloader.handler.domain.status import DownloadStatus

from ...domain.results.records import DownloadMeasurements


class IDownloadStatsRecorder(Protocol):
    async def record(
        self,
        download_id: int,
        observed_at: datetime,
        status: DownloadStatus,
        measurements: DownloadMeasurements,
    ) -> None: ...
