from papilio.infra.db.tools.decorators import transactional
from papilio.infra.db.transaction import active_transaction

from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobRecords,
    IDownloadJobRegistration,
)
from src.apps.core.downloader.handler.app.interfaces.queue import (
    IDownloadJobQueue,
)
from src.apps.core.downloader.handler.domain.dtos.requests import (
    DownloadRequest,
    DownloadTextRequest,
)
from src.apps.core.downloader.handler.domain.results.jobs import (
    DownloadSubmission,
)


class DownloadJobAdmission:
    def __init__(
        self,
        registration: IDownloadJobRegistration,
        records: IDownloadJobRecords,
        queue: IDownloadJobQueue,
    ) -> None:
        self.registration = registration
        self.records = records
        self.queue = queue

    async def submit(self, request: DownloadRequest) -> int:
        """Commit one job and hand its identity to NATS.

        Args:
            request: Profile, source link and optional format.
        Returns:
            The registered job ID, not a broker receipt.
        """
        id = await self.registration.register(request)
        await self.dispatch((id,))
        return id

    async def submit_text(
        self, request: DownloadTextRequest
    ) -> tuple[DownloadSubmission, ...]:
        """Commit a set of jobs and hand their identities to NATS.

        Args:
            request: Profile, link text and optional format.
        Returns:
            One registration result per input link, in input order.
        """
        submissions = await self.registration.register_text(request)
        await self.dispatch(
            tuple(
                item.download_id
                for item in submissions
                if item.download_id is not None
            )
        )
        return submissions

    async def dispatch(self, ids: tuple[int, ...]) -> None:
        """Publish committed identities once and record local refusals.

        Args:
            ids: Job IDs from a completed registration transaction.
        Raises:
            RuntimeError: An outer transaction still owns the registration.
        """
        if active_transaction() is not None:
            raise RuntimeError("Dispatch download jobs after commit")
        if ids:
            rejected = await self.queue.publish(ids)
            if rejected:
                await self._mark_unqueued(rejected)

    async def enqueue_ready(self, profile_id: int, download_id: int) -> bool:
        """Hand an owned ready job to NATS without creating another job.

        Args:
            profile_id: Owner of the existing job.
            download_id: Job selected for another publication attempt.
        Returns:
            Whether the job was owned and ready before publication.
        """
        ready = await self._is_owned_ready(profile_id, download_id)
        if ready:
            await self.dispatch((download_id,))
        return ready

    @transactional
    async def cancel_ready(self, profile_id: int, download_id: int) -> bool:
        """Cancel an owned ready job before the worker claims it.

        Args:
            profile_id: Owner of the existing job.
            download_id: Job selected for cancellation.
        Returns:
            Whether the job changed to cancelled.
        """
        cancelled = await self.records.cancel_ready(profile_id, download_id)
        return cancelled

    @transactional
    async def _is_owned_ready(self, profile_id: int, download_id: int) -> bool:
        ready = await self.records.is_owned_ready(profile_id, download_id)
        return ready

    @transactional
    async def _mark_unqueued(self, ids: tuple[int, ...]) -> None:
        await self.records.mark_unqueued(ids)
