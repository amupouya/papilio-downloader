from typing import Protocol

from src.apps.core.downloader.download.domain.results.formats import (
    DownloadFormatInspection,
)


class IDownloadFormatInspection(Protocol):
    async def inspect_text(self, text: str) -> DownloadFormatInspection: ...

    async def inspect(self, url: str) -> DownloadFormatInspection: ...
