from typing import Protocol

from src.apps.core.downloader.download.domain.results.files import (
    DownloadItem,
)
from src.apps.core.downloader.download.domain.results.selections import (
    DownloadFile,
)


class IDownloadFileStorage(Protocol):
    async def store(
        self, position: int, file: DownloadFile
    ) -> DownloadItem: ...
