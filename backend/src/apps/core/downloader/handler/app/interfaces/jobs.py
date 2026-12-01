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
from src.apps.core.downloader.handler.domain.enums.status import DownloadStatus
from src.apps.core.downloader.handler.domain.models.db import DownloadJobModel
from src.apps.core.downloader.handler.domain.models.work import (
    ClaimedDownload,
    DownloadJobCompletion,
    DownloadJobSummary,
    DownloadJobView,
    DownloadSubmission,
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

    async def dispatch(self, ids: tuple[int, ...]) -> None: ...


class IDownloadJobRegistration(Protocol):
    async def register(self, request: DownloadRequest) -> int: ...

    async def register_text(
        self, request: DownloadTextRequest
    ) -> tuple[DownloadSubmission, ...]: ...


class IDownloadJobStatus(Protocol):
    async def list_owned(
        self, profile_id: int, query: DownloadJobPage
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

    async def mark_unqueued(self, ids: Sequence[int]) -> None: ...

    async def cancel_ready(
        self, profile_id: int, download_id: int
    ) -> bool: ...

    async def claim(self, download_id: int) -> ClaimedDownload | None: ...

    async def mark_stale_running(
        self, *, age: timedelta, limit: int
    ) -> int: ...

    async def finish(
        self,
        download_id: int,
        completion: DownloadJobCompletion,
    ) -> datetime | None: ...


class IDownloadJobLifecycleService(Protocol):
    async def claim(self, download_id: int) -> ClaimedDownload | None: ...

    async def recover_running(self, query: DownloadRecovery) -> int: ...

    async def finish(
        self,
        download_id: int,
        completion: DownloadJobCompletion,
    ) -> bool: ...


class IDownloadJobRunner(Protocol):
    async def run(self, download_id: int) -> None: ...
