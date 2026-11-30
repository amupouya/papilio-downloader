from dataclasses import dataclass, field
from typing import NotRequired, TypedDict

from src.apps.core.downloader.download.domain.models.files import DownloadItem
from src.apps.core.downloader.handler.domain.enums.status import DownloadStatus
from src.apps.core.media.formats.domain.enums.format import OutputFormat
from src.shared.enums.channels import DownloadChannel


class JobItem(TypedDict):
    position: int
    file_id: NotRequired[int]
    reason: NotRequired[str]
    channel: NotRequired[str]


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
