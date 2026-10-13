from papilio.infra.db.tools.decorators import transactional

from src.modules.delivery.interfaces import DeliveredOrigin, ItemData


class ReceiptOrigins:
    def __init__(self, data: ItemData):
        self.data = data

    @transactional
    async def origins(self, owner: int) -> tuple[DeliveredOrigin, ...]:
        return await self.data.origins(owner)
