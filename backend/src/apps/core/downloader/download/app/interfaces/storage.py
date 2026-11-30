from typing import Protocol

from src.apps.core.downloader.download.domain.models.files import (
    DownloadItem,
    DownloadStored,
)
from src.apps.core.downloader.download.domain.models.selections import (
    BorrowedFile,
    DownloadMember,
)
from src.apps.core.media.formats.domain.enums.format import OutputFormat
from src.shared.media.results import MediaAsset, MediaBody


class IDownloadTransfer(Protocol):
    async def store(
        self,
        position: int,
        member: DownloadMember,
        *,
        download_id: int | None = None,
        output_format: OutputFormat = OutputFormat.ORIGINAL,
    ) -> DownloadItem: ...


class IDownloadFileStorage(Protocol):
    async def store_asset(
        self,
        position: int,
        asset: MediaAsset,
        body: MediaBody,
        *,
        download_id: int | None = None,
        output_format: OutputFormat = OutputFormat.ORIGINAL,
    ) -> DownloadStored: ...

    async def store_borrowed(
        self,
        position: int,
        file: BorrowedFile,
        *,
        download_id: int | None = None,
        output_format: OutputFormat = OutputFormat.ORIGINAL,
    ) -> DownloadStored: ...
