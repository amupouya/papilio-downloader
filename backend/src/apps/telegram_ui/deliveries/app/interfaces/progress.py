from typing import Protocol

from src.apps.core.downloader.process.domain.results.samples import (
    TransferProgress,
)
from src.apps.telegram_ui.deliveries.domain.results.progress import (
    DeliveryMessage,
    PendingDelivery,
)
from src.apps.telegram_ui.deliveries.domain.status import DeliveryStatus


class ITelegramProgressCards(Protocol):
    async def pending(
        self, delivery: PendingDelivery, sample: TransferProgress | None
    ) -> None: ...

    async def sending(self, message: DeliveryMessage) -> None: ...

    async def finished(
        self, message: DeliveryMessage, status: DeliveryStatus, count: int
    ) -> None: ...
