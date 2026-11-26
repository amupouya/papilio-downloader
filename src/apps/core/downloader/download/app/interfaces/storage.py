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
        self,
        position: int,
        member: DownloadMember,
        *,
        download_id: int | None = None,
    ) -> DownloadItem: ...


class IDownloadFileStorage(Protocol):
    async def store_asset(
        self,
        position: int,
        asset: MediaAsset,
        body: MediaBody,
        *,
        download_id: int | None = None,
    ) -> DownloadStored: ...

    async def store_borrowed(
        self,
        position: int,
        file: BorrowedFile,
        *,
        download_id: int | None = None,
    ) -> DownloadStored: ...
