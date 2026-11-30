"""PostgreSQL contracts consumed by the application services."""

from typing import Protocol

from src.apps.core.downloader.stats.domain.dtos.series import (
    DownloadStatsRange,
)
from src.apps.core.downloader.stats.domain.dtos.sources import (
    DownloadSourceRange,
)
from src.apps.core.downloader.stats.domain.models.db import DownloadStatModel
from src.apps.core.downloader.stats.domain.models.series import (
    DownloadStatsPoint,
)
from src.apps.core.downloader.stats.domain.models.sources import (
    DownloadSourceStats,
)


class IDownloadStatRepository(Protocol):
    async def record(self, row: DownloadStatModel) -> None: ...

    async def series(
        self, query: DownloadStatsRange
    ) -> tuple[DownloadStatsPoint, ...]: ...

    async def sources(
        self, query: DownloadSourceRange
    ) -> tuple[DownloadSourceStats, ...]: ...
