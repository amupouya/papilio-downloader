from datetime import timedelta
from typing import Protocol

from src.apps.core.downloader.handler.domain.enums.status import DownloadStatus
from src.apps.core.downloader.process.domain.models.samples import (
    TransferProgress,
)
from src.apps.core.storage.files.app.interfaces.progress import (
    IFileTransferObserver,
)


class IProcessSamples(Protocol):
    async def find(self, download_id: int) -> TransferProgress | None: ...

    async def save(
        self, download_id: int, sample: TransferProgress, *, ttl: timedelta
    ) -> None: ...

    async def delete(self, download_id: int) -> None: ...


class ILiveProgress(Protocol):
    async def find(
        self, download_id: int, status: DownloadStatus
    ) -> TransferProgress | None: ...


class IProcessObserver(Protocol):
    async def converting(
        self, download_id: int, position: int, timeout_seconds: int
    ) -> None: ...

    async def watch(
        self, download_id: int, position: int, total_bytes: int | None
    ) -> IFileTransferObserver: ...

    async def clear(self, download_id: int) -> None: ...
