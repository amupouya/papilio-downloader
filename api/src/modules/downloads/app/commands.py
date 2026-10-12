from uuid import uuid4

from papilio.infra.db.tools.decorators import transactional

from src.modules.billing.interfaces import QuotaExceeded, Quotas
from src.modules.downloads.domain.records import JobRecord, Rejected
from src.modules.downloads.interfaces import Jobs
from src.modules.sources.interfaces import ISourceTransfers


class Commands:
    def __init__(
        self,
        jobs: Jobs,
        quotas: Quotas,
        max_bytes: int,
        sources: ISourceTransfers,
    ):
        self.repository, self.quotas, self.max_bytes = jobs, quotas, max_bytes
        self.sources = sources

    @transactional
    async def admit(
        self,
        owner: int,
        key: str,
        url: str,
        status_message_id: int | None = None,
    ) -> JobRecord:
        try:
            self.sources.validate(url)
        except ValueError:
            raise Rejected("unsafe_url") from None
        await self.repository.gate()
        previous = await self.repository.by_key(owner, key)
        if previous:
            if previous.url != url:
                raise Rejected("idempotency_conflict")
            return previous
        await self.repository.capacity(owner)
        id = str(uuid4())
        try:
            await self.quotas.reserve(id, owner, self.max_bytes)
        except QuotaExceeded:
            raise Rejected("quota_exceeded") from None
        job = JobRecord(
            id, owner, url, "queued", status_message_id=status_message_id
        )
        await self.repository.insert(job, key)
        return job

    @transactional
    async def cancel(self, owner: int, id: str) -> str:
        result = await self.repository.cancel(id, owner)
        if result == "cancelled":
            await self.quotas.settle(id, 0)
        return result
