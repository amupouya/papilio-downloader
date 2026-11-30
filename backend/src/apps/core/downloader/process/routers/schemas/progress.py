from datetime import datetime

from papilio.schemas.outputs import BaseOutput

from src.apps.core.downloader.handler.domain.enums.status import DownloadStatus
from src.apps.core.downloader.handler.routers.schemas.jobs import (
    DownloadItemOutput,
)


class TransferProgressOutput(BaseOutput):
    position: int
    total_bytes: int | None
    received_bytes: int
    uploaded_bytes: int
    download_rate: float | None
    upload_rate: float | None
    observed_at: datetime


class AdminProcessOutput(BaseOutput):
    id: int
    status: DownloadStatus
    items: tuple[DownloadItemOutput, ...]
    failure: str | None
    progress: TransferProgressOutput | None
    complete_in: int | None


class PublicProcessOutput(BaseOutput):
    id: int
    status: DownloadStatus
    position: int | None
    complete_in: int | None


class ProcessAccessOutput(BaseOutput):
    token: str
    expires_at: datetime
