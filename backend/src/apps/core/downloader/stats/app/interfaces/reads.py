from typing import Protocol

from ...domain.dtos.series import DownloadStatsRange
from ...domain.results.series import DownloadStatsReport


class IDownloadStats(Protocol):
    async def series(
        self, query: DownloadStatsRange
    ) -> DownloadStatsReport: ...
