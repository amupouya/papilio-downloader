from datetime import timedelta

from dishka import AsyncContainer
from papilio.infra.db.tools.decorators import transactional
from papilio.infra.scopes import Inject, request_scoped

from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobRecords,
)
from src.apps.core.downloader.handler.domain.dtos.requests import (
    DownloadRecovery,
)
from src.apps.core.downloader.handler.domain.results.jobs import (
    ClaimedDownload,
    DownloadJobCompletion,
)
from src.apps.core.downloader.stats.app.interfaces.records import (
    IDownloadStatsRecorder,
)
from src.apps.core.downloader.stats.domain.results.records import (
    DownloadMeasurements,
)


class DownloadJobExecution:
    def __init__(self, container: AsyncContainer) -> None:
        self.container = container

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
    async def recover_running(
        self,
        query: DownloadRecovery,
        *,
        records: IDownloadJobRecords = Inject(),
    ) -> int:
        """Mark a bounded set of jobs with unconfirmed outcomes as unknown.

        Args:
            query: Minimum running age in seconds and maximum rows per tick.
            records: Request-owned job repository.
        Returns:
            Number of jobs changed.
        """
        count = await records.mark_stale_running(
            age=timedelta(seconds=query.older_than_seconds), limit=query.limit
        )
        return count

    @request_scoped
    @transactional
    async def finish(
        self,
        download_id: int,
        completion: DownloadJobCompletion,
        *,
        records: IDownloadJobRecords = Inject(),
        stats: IDownloadStatsRecorder = Inject(),
    ) -> bool:
        """Commit the worker's outcome and its statistics together.

        Args:
            download_id: Identity of the job previously claimed by the worker.
            completion: Terminal outcome and measurements of committed files.
            records: Request-owned job repository.
            stats: Recorder using the same transaction.
        Returns:
            True after both writes, or False if the job no longer accepts
            completion. Storage failures and cancellation still propagate.
        """
        observed_at = await records.finish(download_id, completion)
        if observed_at is not None:
            measurements = DownloadMeasurements(
                channel=completion.channel,
                stored_files=completion.stored_files,
                stored_bytes=completion.stored_bytes,
            )
            await stats.record(
                download_id, observed_at, completion.status, measurements
            )
        return observed_at is not None
