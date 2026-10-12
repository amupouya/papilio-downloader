import logging
from uuid import UUID, uuid4

from papilio.infra.db.tools.decorators import transactional

from downloader_contracts.api import (
    DeliveryRequest,
    ProgressNotice,
    TransferProgress,
)
from src.modules.billing.interfaces import Quotas
from src.modules.delivery.interfaces import IDeliveryCommands
from src.modules.downloads.app.queries import job_view
from src.modules.downloads.domain.records import JobRecord
from src.modules.downloads.interfaces import Jobs
from src.modules.sources.interfaces import ISourceTransfers
from src.modules.storage.interfaces import IArtifactCleanup

logger = logging.getLogger(__name__)


class Worker:
    def __init__(
        self,
        jobs: Jobs,
        quotas: Quotas,
        transfer: ISourceTransfers,
        delivery: IDeliveryCommands,
        artifacts: IArtifactCleanup,
    ):
        self.jobs, self.quotas = jobs, quotas
        self.transfer, self.delivery, self.artifacts = (
            transfer,
            delivery,
            artifacts,
        )

    @transactional
    async def _claim(self, id: str, token: str) -> JobRecord | None:
        job = await self.jobs.claim(id, token)
        return job

    @transactional
    async def _progress(
        self,
        id: str,
        token: str,
        size: int,
        snapshot: TransferProgress | None = None,
    ) -> bool:
        updated = await self.jobs.progress(id, token, size, snapshot)
        return updated

    @transactional
    async def _read(self, id: str) -> JobRecord | None:
        job = await self.jobs.get(id)
        return job

    async def _report(self, id: str) -> None:
        job = await self._read(id)
        if job is not None and job.status_message_id is not None:
            await self.delivery.progress(
                ProgressNotice(
                    owner_id=job.owner_id,
                    message_id=job.status_message_id,
                    job=job_view(job),
                )
            )

    @transactional
    async def _prepare(
        self,
        id: str,
        token: str,
        size: int,
        filename: str,
        source_url: str | None = None,
    ) -> JobRecord | None:
        if await self.jobs.delivering(id, token, size, filename, source_url):
            job = await self.jobs.get(id)
            return job
        if await self.jobs.finish(id, token, "cancelled", "cancelled"):
            await self.quotas.settle(id, 0)
        return None

    @transactional
    async def _finish(
        self,
        id: str,
        token: str,
        status: str,
        error: str | None,
        receipt: int | None = None,
        consumed: int | None = None,
    ) -> bool:
        changed = await self.jobs.finish(id, token, status, error, receipt)
        if changed and consumed is not None:
            await self.quotas.settle(id, consumed)
        return changed

    @transactional
    async def pending(self) -> list[str]:
        pending = await self.jobs.recover()
        return pending

    async def process(self, id: str) -> None:
        token = str(uuid4())
        job = await self._claim(id, token)
        if not job:
            return

        async def progress(snapshot: TransferProgress | int) -> bool:
            report = (
                snapshot
                if isinstance(snapshot, TransferProgress)
                else TransferProgress(bytes=snapshot)
            )
            updated = await self._progress(id, token, report.bytes, report)
            if updated:
                await self._report(id)
            return updated

        try:
            file = await self.transfer.download(id, token, job.url, progress)
        except (ValueError, OSError) as error:
            allowed = {
                "unsafe_url",
                "transfer_failed",
                "source_unavailable",
                "direct_link_required",
                "too_large",
                "incomplete_file",
                "too_many_redirects",
                "cancelled",
                "storage_full",
                "login_required",
                "unsupported_source",
                "collection_unsupported",
                "spotify_unavailable",
                "matching_track_unavailable",
                "source_auth_unavailable",
            }
            code = str(error) if str(error) in allowed else "transfer_failed"
            changed = await self._finish(
                id,
                token,
                "cancelled" if code == "cancelled" else "failed",
                code,
                consumed=0,
            )
            await self.artifacts.remove(id, token)
            if changed:
                await self._report(id)
                if job.status_message_id is None:
                    await self.delivery.notice(job.owner_id, code)
            return

        size, filename = file.bytes, file.filename
        prepared = await self._prepare(
            id, token, size, filename, file.source_url
        )
        if not prepared:
            await self.artifacts.remove(id, token)
            return
        if prepared.token is None:
            raise ValueError("Missing delivery token")
        await self._report(id)
        evidence = await self.delivery.send(
            DeliveryRequest(
                id=UUID(prepared.id),
                token=UUID(prepared.token),
                owner_id=prepared.owner_id,
                filename=prepared.filename,
                bytes=prepared.bytes,
                source_url=prepared.source_url,
            )
        )
        receipt = evidence.receipt
        sent = evidence.outcome == "sent"
        known_failure = evidence.outcome == "rejected"
        status = (
            "completed"
            if sent
            else "failed"
            if known_failure
            else "delivery_unknown"
        )
        error_code = (
            None
            if sent
            else "delivery_failed"
            if known_failure
            else "delivery_unknown"
        )
        consumed = size if sent else 0 if known_failure else None
        changed = await self._finish(
            id, token, status, error_code, receipt if sent else None, consumed
        )
        if changed and (sent or known_failure):
            await self.artifacts.remove(id, token)
        if changed:
            await self._report(id)
            if error_code and prepared.status_message_id is None:
                await self.delivery.notice(prepared.owner_id, error_code)
        logger.info("job=%s status=%s bytes=%d", id, status, size)
