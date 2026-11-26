from anyio import create_task_group

from src.apps.telegram_ui.deliveries.app.interfaces.records import (
    ITelegramDeliveryExecution,
    ITelegramFileDelivery,
)
from src.apps.telegram_ui.deliveries.domain.results.records import (
    DeliveryOutcome,
)
from src.apps.telegram_ui.deliveries.domain.status import DeliveryStatus


class TelegramDeliveryWorker:
    def __init__(
        self,
        execution: ITelegramDeliveryExecution,
        gateway: ITelegramFileDelivery,
    ) -> None:
        self.execution = execution
        self.gateway = gateway

    async def run(self, limit: int) -> int:
        """Deliver a bounded batch using independent native request scopes."""
        ids = await self.execution.due(limit)
        async with create_task_group() as group:
            for id in ids:
                group.start_soon(self._deliver, id)
        return len(ids)

    async def _deliver(self, id: int) -> None:
        ready = await self.execution.prepare(id)
        if ready is None:
            return
        result = DeliveryOutcome(DeliveryStatus.UNKNOWN)
        try:
            result = await self.gateway.send(ready)
        finally:
            await self.execution.finish(ready, result)
