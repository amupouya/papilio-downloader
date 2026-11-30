from typing import Protocol

from src.apps.core.downloader.stats.domain.models.series import (
    DownloadStatsReport,
)

from ...domain.dtos.series import DownloadStatsRange


class IDownloadStats(Protocol):
    async def series(
        self, query: DownloadStatsRange
    ) -> DownloadStatsReport: ...
