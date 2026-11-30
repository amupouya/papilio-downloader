from typing import Protocol

from src.apps.core.downloader.stats.domain.dtos.series import (
    DownloadStatsRange,
)
from src.apps.core.downloader.stats.domain.models.series import (
    DownloadStatsReport,
)


class IDownloadStats(Protocol):
    async def series(
        self, query: DownloadStatsRange
    ) -> DownloadStatsReport: ...
