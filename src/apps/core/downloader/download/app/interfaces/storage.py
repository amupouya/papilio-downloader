from typing import Protocol

from src.apps.core.downloader.download.domain.results.files import (
    DownloadItem,
    DownloadStored,
)
from src.apps.core.downloader.download.domain.results.selections import (
    BorrowedFile,
    DownloadMember,
)
from src.shared.media.results import MediaAsset, MediaBody


class IDownloadTransfer(Protocol):
    async def store(
        self, position: int, member: DownloadMember
    ) -> DownloadItem: ...


class IDownloadFileStorage(Protocol):
    async def store_asset(
        self, position: int, asset: MediaAsset, body: MediaBody
    ) -> DownloadStored: ...

    async def store_borrowed(
        self, position: int, file: BorrowedFile
    ) -> DownloadStored: ...
