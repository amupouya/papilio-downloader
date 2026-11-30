from typing import Protocol

from src.apps.core.downloader.stats.domain.models.sources import (
    DownloadSourceStats,
)

from ...domain.dtos.sources import DownloadSourceRange


class IDownloadSourceStats(Protocol):
    async def sources(
        self, query: DownloadSourceRange
    ) -> tuple[DownloadSourceStats, ...]: ...
