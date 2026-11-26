from dataclasses import dataclass, field
from typing import NotRequired, TypedDict

from src.apps.core.downloader.handler.domain.status import DownloadStatus


class JobItem(TypedDict):
    position: int
    file_id: NotRequired[int]
    reason: NotRequired[str]
    channel: NotRequired[str]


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
