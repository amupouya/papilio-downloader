from typing import Protocol

from src.apps.core.downloader.download.domain.results.files import (
    DownloadStored,
)
from src.apps.core.downloader.download.domain.results.selections import (
    BorrowedFile,
)
from src.shared.media.results import MediaAsset, MediaBody


class IDownloadFileStorage(Protocol):
    async def store(
        self, position: int, asset: MediaAsset, body: MediaBody
    ) -> DownloadStored: ...

    async def store_borrowed(
        self, position: int, source: BorrowedFile
    ) -> DownloadStored: ...
