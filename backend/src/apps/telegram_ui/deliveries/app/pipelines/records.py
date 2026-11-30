from anyio import create_task_group

from src.apps.core.downloader.handler.domain.status import DownloadStatus
from src.apps.core.downloader.process.app.interfaces.progress import (
    ILiveProgress,
)
from src.apps.telegram_ui.deliveries.app.interfaces.progress import (
    ITelegramProgressCards,
)
from src.apps.telegram_ui.deliveries.app.interfaces.records import (
    ITelegramDeliveryExecution,
    ITelegramFileDelivery,
)
from src.apps.telegram_ui.deliveries.domain.results.progress import (
    DeliveryMessage,
)
from src.apps.telegram_ui.deliveries.domain.results.records import (
    DeliveryOutcome,
    ReadyDelivery,
)
from src.apps.telegram_ui.deliveries.domain.status import DeliveryStatus


class TelegramDeliveryWorker:
    def __init__(
        self,
        execution: ITelegramDeliveryExecution,
        gateway: ITelegramFileDelivery,
        progress: ILiveProgress,
        cards: ITelegramProgressCards,
    ) -> None:
        self.execution = execution
        self.gateway = gateway
        self.progress = progress
        self.cards = cards

    async def run(self, limit: int) -> int:
        """Deliver a bounded batch using independent native request scopes."""
        ids = await self.execution.due(limit)
        async with create_task_group() as group:
            for id in ids:
                group.start_soon(self._deliver, id)
        return len(ids)

    async def _deliver(self, id: int) -> None:
        prepared = await self.execution.prepare(id)
        if prepared is not None and prepared.kind == "pending":
            sample = (
                await self.progress.find(
                    prepared.running_job, DownloadStatus.RUNNING
                )
                if prepared.running_job is not None
                else None
            )
            await self.cards.pending(prepared, sample)
        elif prepared is not None:
            await self._send(prepared)

    async def _send(self, ready: ReadyDelivery) -> None:
        result = DeliveryOutcome(DeliveryStatus.UNKNOWN)
        try:
            async with create_task_group() as group:
                if ready.message_id is not None and ready.files:
                    group.start_soon(
                        self.cards.sending,
                        DeliveryMessage(
                            ready.id,
                            ready.chat_id,
                            ready.message_id,
                            ready.access,
                            ready.texts,
                            ready.status_button,
                        ),
                    )
                result = await self.gateway.send(ready)
        finally:
            message_id = await self.execution.finish(ready, result)
            if message_id is not None:
                await self.cards.finished(
                    DeliveryMessage(
                        ready.id,
                        ready.chat_id,
                        message_id,
                        ready.access,
                        ready.texts,
                        ready.status_button,
                    ),
                    result.status,
                    len(result.confirmed),
                )
