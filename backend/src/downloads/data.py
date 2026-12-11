from dataclasses import dataclass, field
from enum import StrEnum

from src.apps.core.downloader.download.domain.models.files import DownloadItem
from src.apps.core.media.formats.domain.enums.format import OutputFormat
from src.downloads.types import JobItem
from src.shared.enums.channels import DownloadChannel


class DownloadStatus(StrEnum):
    READY = "ready"
    RUNNING = "running"
    UNKNOWN = "unknown"
    STORED = "stored"
    PARTIAL = "partial"
    FAILED = "failed"
    CANCELLED = "cancelled"

    @classmethod
    def from_outcome(
        cls, *, stored: int, total: int, failure: str | None
    ) -> "DownloadStatus":
        if not stored:
            result = cls.FAILED
        elif stored != total or failure is not None:
            result = cls.PARTIAL
        else:
            result = cls.STORED
        return result


@dataclass(frozen=True, slots=True)
class DownloadJobCompletion:
    status: DownloadStatus
    items: tuple[DownloadItem, ...]
    channel: DownloadChannel | None
    failure: str | None
    stored_files: int
    stored_bytes: int


@dataclass(frozen=True, slots=True)
class DownloadJobView:
    id: int
    status: DownloadStatus
    items: tuple[JobItem, ...]
    failure: str | None = None


@dataclass(frozen=True, slots=True)
class DownloadJobSummary:
    id: int
    status: DownloadStatus


@dataclass(frozen=True, slots=True)
class DownloadSubmission:
    offset: int
    download_id: int | None = None
    error: str | None = None


@dataclass(frozen=True, slots=True)
class ClaimedDownload:
    source_url: str = field(repr=False)
    output_format: OutputFormat = OutputFormat.ORIGINAL
