import logging
from uuid import uuid4

from papilio.infra.db.tools.decorators import transactional

from src.modules.billing.interfaces import Quotas
from src.modules.downloads.domain.records import JobRecord
from src.modules.downloads.interfaces import (
    Artifacts,
    Delivery,
    Jobs,
    Transfer,
)

logger = logging.getLogger(__name__)


class Worker:
    def __init__(
        self,
        jobs: Jobs,
        quotas: Quotas,
        transfer: Transfer,
        delivery: Delivery,
        artifacts: Artifacts,
    ):
        self.jobs, self.quotas = jobs, quotas
        self.transfer, self.delivery, self.artifacts = (
            transfer,
            delivery,
            artifacts,
        )

    @transactional
    async def _claim(self, id: str, token: str) -> JobRecord | None:
        return await self.jobs.claim(id, token)

    @transactional
    async def _progress(self, id: str, token: str, size: int) -> bool:
        return await self.jobs.progress(id, token, size)

    @transactional
    async def _prepare(
        self, id: str, token: str, size: int, filename: str
    ) -> JobRecord | None:
        if await self.jobs.delivering(id, token, size, filename):
            return await self.jobs.get(id)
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
        return await self.jobs.recover()

    async def process(self, id: str) -> None:
        token = str(uuid4())
        job = await self._claim(id, token)
        if not job:
            return

        async def progress(size: int) -> bool:
            return await self._progress(id, token, size)

        try:
            size, filename = await self.transfer.download(
                id, token, job.url, progress
            )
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
            }
            code = str(error) if str(error) in allowed else "transfer_failed"
            changed = await self._finish(
                id,
                token,
                "cancelled" if code == "cancelled" else "failed",
                code,
                consumed=0,
            )
            self.artifacts.remove(id, token)
            if changed:
                await self.delivery.notice(job.owner_id, code)
            return

        prepared = await self._prepare(id, token, size, filename)
        if not prepared:
            self.artifacts.remove(id, token)
            return
        outcome, receipt = await self.delivery.send(prepared)
        sent = outcome == "sent" and receipt is not None and receipt > 0
        known_failure = outcome == "rejected"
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
            self.artifacts.remove(id, token)
        if changed and error_code:
            await self.delivery.notice(prepared.owner_id, error_code)
        logger.info("job=%s status=%s bytes=%d", id, status, size)
