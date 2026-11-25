from papilio.schemas.outputs import BaseOutput
from papilio.types.aliases import IdType

from src.apps.core.downloader.handler.domain.dtos.requests import (
    DownloadJobBatch,
)
from src.apps.core.downloader.handler.domain.status import DownloadStatus


class DownloadAcceptedOutput(BaseOutput):
    id: int
    queued: bool


class DownloadSubmissionOutput(BaseOutput):
    offset: int
    download_id: int | None
    error: str | None


class DownloadJobSummaryOutput(BaseOutput):
    id: int
    status: DownloadStatus


class DownloadItemOutput(BaseOutput):
    position: int
    file_id: int | None = None
    reason: str | None = None


class DownloadJobOutput(BaseOutput):
    id: int
    status: DownloadStatus
    items: tuple[DownloadItemOutput, ...]
    failure: str | None


class OwnedJobBatch(DownloadJobBatch):
    profile_id: IdType
