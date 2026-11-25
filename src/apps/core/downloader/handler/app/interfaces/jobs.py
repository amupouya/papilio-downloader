from typing import Protocol

from src.apps.core.downloader.handler.domain.dtos.requests import (
    DownloadRequest,
)
from src.apps.core.downloader.handler.domain.models.jobs import (
    DownloadJobModel,
)
from src.apps.core.downloader.handler.domain.results.jobs import (
    ClaimedDownload,
    DownloadJobView,
    JobItem,
)
from src.apps.core.downloader.handler.domain.status import DownloadStatus


class IDownloadHandler(Protocol):
    async def submit(self, request: DownloadRequest) -> int: ...

    async def enqueue_ready(
        self, profile_id: int, download_id: int
    ) -> bool: ...


class IDownloadJobStatus(Protocol):
    async def find_owned(
        self, profile_id: int, download_id: int
    ) -> DownloadJobView | None: ...


class IDownloadJobRecords(IDownloadJobStatus, Protocol):
    async def create(self, data: DownloadJobModel) -> DownloadJobModel: ...

    async def claim(self, download_id: int) -> str | None: ...

    async def finish(
        self,
        download_id: int,
        status: DownloadStatus,
        items: list[JobItem],
        failure: str | None,
    ) -> bool: ...


class IDownloadJobExecution(Protocol):
    async def register(self, profile_id: int, source_url: str) -> int: ...

    async def claim(self, download_id: int) -> ClaimedDownload | None: ...

    async def finish(
        self,
        download_id: int,
        status: DownloadStatus,
        items: list[JobItem],
        failure: str | None,
    ) -> None: ...


class IDownloadJobRunner(Protocol):
    async def run(self, download_id: int) -> None: ...
