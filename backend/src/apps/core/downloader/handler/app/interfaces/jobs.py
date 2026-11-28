from collections.abc import Sequence
from datetime import datetime, timedelta
from typing import Protocol

from papilio.schemas.results import PagedType

from src.apps.core.downloader.handler.domain.dtos.requests import (
    DownloadJobBatch,
    DownloadJobPage,
    DownloadRecovery,
    DownloadRequest,
    DownloadTextRequest,
)
from src.apps.core.downloader.handler.domain.models.jobs import (
    DownloadJobModel,
)
from src.apps.core.downloader.handler.domain.results.jobs import (
    ClaimedDownload,
    DownloadJobSummary,
    DownloadJobView,
    DownloadSubmission,
    JobItem,
)
from src.apps.core.downloader.handler.domain.status import DownloadStatus
from src.apps.core.downloader.stats.domain.results.records import (
    DownloadMeasurements,
)


class IDownloadJobAdmission(Protocol):
    async def submit(self, request: DownloadRequest) -> int: ...

    async def submit_text(
        self, request: DownloadTextRequest
    ) -> tuple[DownloadSubmission, ...]: ...

    async def enqueue_ready(
        self, profile_id: int, download_id: int
    ) -> bool: ...

    async def cancel_ready(
        self, profile_id: int, download_id: int
    ) -> bool: ...


class IDownloadJobStatus(Protocol):
    async def list_owned(
        self, query: DownloadJobPage
    ) -> PagedType[DownloadJobSummary]: ...

    async def find_owned(
        self, profile_id: int, download_id: int
    ) -> DownloadJobView | None: ...

    async def state_owned(
        self, profile_id: int, download_id: int
    ) -> DownloadStatus | None: ...

    async def find_owned_batch(
        self, profile_id: int, request: DownloadJobBatch
    ) -> tuple[DownloadJobView, ...]: ...


class IDownloadJobRecords(Protocol):
    async def create(self, data: DownloadJobModel) -> DownloadJobModel: ...

    async def page_owned(
        self,
        profile_id: int,
        status: DownloadStatus | None,
        *,
        limit: int,
        offset: int,
    ) -> PagedType[DownloadJobSummary]: ...

    async def bulk_create(
        self, data: Sequence[DownloadJobModel]
    ) -> Sequence[DownloadJobModel]: ...

    async def find_owned(
        self, profile_id: int, download_id: int
    ) -> DownloadJobView | None: ...

    async def find_owned_ids(
        self, profile_id: int, ids: Sequence[int]
    ) -> Sequence[DownloadJobView]: ...

    async def state_owned(
        self, profile_id: int, download_id: int
    ) -> DownloadStatus | None: ...

    async def is_owned_ready(
        self, profile_id: int, download_id: int
    ) -> bool: ...

    async def cancel_ready(
        self, profile_id: int, download_id: int
    ) -> bool: ...

    async def claim(self, download_id: int) -> str | None: ...

    async def mark_stale_running(
        self, *, age: timedelta, limit: int
    ) -> int: ...

    async def finish(
        self,
        download_id: int,
        status: DownloadStatus,
        items: list[JobItem],
        failure: str | None,
    ) -> datetime | None: ...


class IDownloadJobExecution(Protocol):
    async def claim(self, download_id: int) -> ClaimedDownload | None: ...

    async def recover_running(self, query: DownloadRecovery) -> int: ...

    async def finish(
        self,
        download_id: int,
        status: DownloadStatus,
        items: list[JobItem],
        failure: str | None,
        *,
        measurements: DownloadMeasurements,
    ) -> None: ...


class IDownloadJobRunner(Protocol):
    async def run(self, download_id: int) -> None: ...
