from papilio.infra.db.tools.decorators import transactional

from src.modules.delivery.interfaces import DeliveredOrigin, ItemData


class ReceiptOrigins:
    def __init__(self, data: ItemData):
        self.data = data

    @transactional
    async def media(self, owner: int, job: str, index: int) -> dict | None:
        rows = await self.data.by_job(job)
        if index < 0 or index >= len(rows) or rows[index].owner_id != owner:
            return None
        return rows[index].media

    @transactional
    async def origins(self, owner: int) -> tuple[DeliveredOrigin, ...]:
        return await self.data.origins(owner)

    @transactional
    async def known_origins(
        self, owner: int, urls: tuple[str, ...]
    ) -> tuple[str, ...]:
        return await self.data.known_origins(owner, urls)

    @transactional
    async def retryable_origins(self, owner: int, job: str) -> tuple[str, ...]:
        return await self.data.retryable_origins(owner, job)
