from uuid import uuid4

from papilio.infra.db.tools.decorators import transactional

from src.modules.billing.domain.errors import QuotaExceeded
from src.modules.billing.interfaces import Quotas
from src.modules.downloads.domain.records import JobRecord, Rejected
from src.modules.downloads.interfaces import Jobs
from src.modules.sources.public import validate_url


class Commands:
    def __init__(self, jobs: Jobs, quotas: Quotas, max_bytes: int):
        self.repository, self.quotas, self.max_bytes = jobs, quotas, max_bytes

    @transactional
    async def admit(self, owner: int, key: str, url: str) -> JobRecord:
        try:
            validate_url(url)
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
        job = JobRecord(id, owner, url, "queued")
        await self.repository.insert(job, key)
        return job

    @transactional
    async def jobs(self, owner: int) -> list[JobRecord]:
        return await self.repository.by_owner(owner)

    @transactional
    async def usage(self, owner: int) -> dict[str, int]:
        return await self.quotas.usage(owner)

    @transactional
    async def cancel(self, owner: int, id: str) -> str:
        result = await self.repository.cancel(id, owner)
        if result == "cancelled":
            await self.quotas.settle(id, 0)
        return result
