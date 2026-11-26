from collections import defaultdict, deque

from dishka import AsyncContainer
from papilio.infra.db.tools.decorators import transactional
from papilio.infra.scopes import Inject, request_scoped
from papilio.schemas.results import PagedType
from papilio_tasks.apps.outbox import OutboxWriter

from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobRecords,
)
from src.apps.core.downloader.handler.domain.dtos.requests import (
    DownloadJobBatch,
    DownloadJobPage,
    DownloadReady,
)
from src.apps.core.downloader.handler.domain.models.jobs import (
    DownloadJobModel,
)
from src.apps.core.downloader.handler.domain.results.jobs import (
    ClaimedDownload,
    DownloadJobSummary,
    DownloadJobView,
    JobItem,
)
from src.apps.core.downloader.handler.domain.status import DownloadStatus
from src.apps.core.downloader.handler.infra.broker.publishers import (
    download_ready,
)
from src.apps.core.users.profiles.app.interfaces.queries import IUserProfiles


class DownloadJobExecution:
    def __init__(self, container: AsyncContainer) -> None:
        self.container = container

    @request_scoped
    @transactional
    async def register(
        self,
        profile_id: int,
        source_url: str,
        *,
        profiles: IUserProfiles = Inject(),
        records: IDownloadJobRecords = Inject(),
        outbox: OutboxWriter = Inject(),
    ) -> int:
        """Record the download and its event in the same transaction."""
        await profiles.get_by_id(profile_id)
        saved = await records.create(
            DownloadJobModel(
                profile_id=profile_id,
                source_url=source_url,
                status=DownloadStatus.READY,
            )
        )
        await outbox.append(
            download_ready, DownloadReady(download_id=saved.id)
        )
        return saved.id

    @request_scoped
    @transactional
    async def register_batch(
        self,
        profile_id: int,
        source_urls: tuple[str, ...],
        *,
        profiles: IUserProfiles = Inject(),
        records: IDownloadJobRecords = Inject(),
        outbox: OutboxWriter = Inject(),
    ) -> tuple[int, ...]:
        """Register a bounded group after checking its single owner.

        Args:
            profile_id: Registered owner of all entries.
            source_urls: Validated links in text order, including repeats.
            profiles: Profile lookup on the current unit of work.
            records: Job records on the current unit of work.
            outbox: Native writer bound to the same transaction.
        Returns:
            Job IDs in input order. Identical sources receive distinct IDs
            and are assigned in ID order without trusting SQL return order.
        """
        if not source_urls:
            return ()
        await profiles.get_by_id(profile_id)
        rows = await records.bulk_create(
            [
                DownloadJobModel(
                    profile_id=profile_id,
                    source_url=url,
                    status=DownloadStatus.READY,
                )
                for url in source_urls
            ]
        )
        by_url: dict[str, deque[int]] = defaultdict(deque)
        for row in sorted(rows, key=lambda row: row.id):
            by_url[row.source_url].append(row.id)
        ids = tuple(by_url[url].popleft() for url in source_urls)
        await outbox.append_batch(
            download_ready, [DownloadReady(download_id=id) for id in ids]
        )
        return ids

    @request_scoped
    @transactional
    async def enqueue_ready(
        self,
        profile_id: int,
        download_id: int,
        *,
        records: IDownloadJobRecords = Inject(),
        outbox: OutboxWriter = Inject(),
    ) -> bool:
        """Register another event only for an owned, ready job."""
        job = await records.find_owned(profile_id, download_id)
        if job is None or job.status is not DownloadStatus.READY:
            return False
        await outbox.append(
            download_ready, DownloadReady(download_id=download_id)
        )
        return True

    @request_scoped
    @transactional
    async def cancel_ready(
        self,
        profile_id: int,
        download_id: int,
        *,
        records: IDownloadJobRecords = Inject(),
    ) -> bool:
        """Cancel an owned ready job before the worker claims it."""
        cancelled = await records.cancel_ready(profile_id, download_id)
        return cancelled

    @request_scoped
    @transactional
    async def claim(
        self, download_id: int, *, records: IDownloadJobRecords = Inject()
    ) -> ClaimedDownload | None:
        """Claim once and release the database scope before source I/O."""
        source = await records.claim(download_id)
        return ClaimedDownload(source) if source is not None else None

    @request_scoped
    @transactional
    async def finish(
        self,
        download_id: int,
        status: DownloadStatus,
        items: list[JobItem],
        failure: str | None,
        *,
        records: IDownloadJobRecords = Inject(),
    ) -> None:
        """Commit the visible final status and outcomes together."""
        if not await records.finish(download_id, status, items, failure):
            raise RuntimeError("Download is no longer claimed")

    @request_scoped
    async def list_owned(
        self,
        query: DownloadJobPage,
        *,
        records: IDownloadJobRecords = Inject(),
    ) -> PagedType[DownloadJobSummary]:
        """Read recent, optionally filtered jobs for one profile."""
        result = await records.page_owned(
            query.profile_id,
            query.status,
            limit=query.per_page,
            offset=(query.page - 1) * query.per_page,
        )
        return result

    @request_scoped
    async def find_owned(
        self,
        profile_id: int,
        download_id: int,
        *,
        records: IDownloadJobRecords = Inject(),
    ) -> DownloadJobView | None:
        """Read the owner's status without handing off an active session."""
        result = await records.find_owned(profile_id, download_id)
        return result

    @request_scoped
    async def find_owned_batch(
        self,
        profile_id: int,
        request: DownloadJobBatch,
        *,
        records: IDownloadJobRecords = Inject(),
    ) -> tuple[DownloadJobView, ...]:
        """Read owned jobs once, in first-requested order, omitting missing."""
        ids = tuple(dict.fromkeys(request.ids))
        if not ids:
            return ()
        jobs = await records.find_owned_ids(profile_id, ids)
        by_id = {job.id: job for job in jobs}
        return tuple(by_id[id] for id in ids if id in by_id)
