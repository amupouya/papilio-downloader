from dataclasses import dataclass

from src.apps.core.downloader.process.domain.models.samples import (
    TransferProgress,
)
from src.downloads.data import DownloadStatus
from src.downloads.types import JobItem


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
