from typing import Protocol

from src.apps.core.downloader.process.domain.models.samples import (
    TransferProgress,
)
from src.apps.telegram_ui.deliveries.domain.enums.status import DeliveryStatus
from src.apps.telegram_ui.deliveries.domain.models.progress import (
    DeliveryMessage,
    PendingDelivery,
)


class ITelegramProgressCards(Protocol):
    async def pending(
        self, delivery: PendingDelivery, sample: TransferProgress | None
    ) -> None: ...

    async def sending(self, message: DeliveryMessage) -> None: ...

    async def finished(
        self, message: DeliveryMessage, status: DeliveryStatus, count: int
    ) -> None: ...
