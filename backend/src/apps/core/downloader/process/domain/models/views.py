from dataclasses import dataclass

from src.apps.core.downloader.handler.domain.enums.status import DownloadStatus
from src.apps.core.downloader.handler.domain.models.work import JobItem
from src.apps.core.downloader.process.domain.models.samples import (
    TransferProgress,
)


@dataclass(frozen=True, slots=True)
class AdminProcess:
    id: int
    status: DownloadStatus
    items: tuple[JobItem, ...]
    failure: str | None
    progress: TransferProgress | None
    complete_in: int | None


@dataclass(frozen=True, slots=True)
class PublicProcess:
    id: int
    status: DownloadStatus
    position: int | None
    complete_in: int | None
