from typing import Protocol

from ...domain.dtos.sources import DownloadSourceRange
from ...domain.results.sources import DownloadSourceStats


class IDownloadSourceStats(Protocol):
    async def sources(
        self, query: DownloadSourceRange
    ) -> tuple[DownloadSourceStats, ...]: ...
