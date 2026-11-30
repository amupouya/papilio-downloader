import pytest
from anyio import Event, create_task_group, fail_after
from pydantic import SecretStr

from src.apps.core.downloader.handler.domain.status import DownloadStatus
from src.apps.core.downloader.process.domain.results.samples import (
    TransferProgress,
)
from src.apps.telegram.connections.bots.domain.results.accounts import (
    TelegramBotAccess,
)
from src.apps.telegram_ui.deliveries.app.pipelines.records import (
    TelegramDeliveryWorker,
)
from src.apps.telegram_ui.deliveries.domain.results.progress import (
    DeliveryMessage,
    PendingDelivery,
)
from src.apps.telegram_ui.deliveries.domain.results.records import (
    DeliveryFile,
    DeliveryOutcome,
    DeliveryPreparation,
    ReadyDelivery,
)
from src.apps.telegram_ui.deliveries.domain.status import DeliveryStatus
from src.shared.enums.channels import DownloadChannel

pytestmark = pytest.mark.unit


async def test_new_tick_can_update_a_card_during_another_upload() -> None:
    sending = Event()
    release = Event()
    refreshed: list[int] = []
    access = TelegramBotAccess(SecretStr("123456:test-token"), None)

    class Execution:
        async def due(self, limit: int) -> tuple[int, ...]:
            return (2,) if sending.is_set() else (1,)

        async def prepare(self, id: int) -> DeliveryPreparation:
            if id == 1:
                prepared: DeliveryPreparation = ReadyDelivery(
                    1,
                    101,
                    201,
                    access,
                    (DeliveryFile(7, 8, DownloadChannel.PH),),
                    False,
                )
            else:
                prepared = PendingDelivery(
                    DeliveryMessage(2, 202, 302, access, {}), 0, 1, 8
                )
            return prepared

        async def finish(
            self, delivery: ReadyDelivery, outcome: DeliveryOutcome
        ) -> int | None:
            return None

    class Files:
        async def send(self, delivery: ReadyDelivery) -> DeliveryOutcome:
            sending.set()
            await release.wait()
            return DeliveryOutcome(DeliveryStatus.SENT)

    class Samples:
        async def find(
            self, download_id: int, status: DownloadStatus
        ) -> TransferProgress | None:
            return None

    class Cards:
        async def pending(
            self, delivery: PendingDelivery, sample: TransferProgress | None
        ) -> None:
            refreshed.append(delivery.message.delivery_id)

        async def sending(self, message: DeliveryMessage) -> None:
            pass

        async def finished(
            self, message: DeliveryMessage, status: DeliveryStatus, count: int
        ) -> None:
            pass

    worker = TelegramDeliveryWorker(Execution(), Files(), Samples(), Cards())
    with fail_after(2):
        async with create_task_group() as group:
            group.start_soon(worker.run, 8)
            await sending.wait()
            assert await worker.run(8) == 1
            assert refreshed == [2]
            assert not release.is_set()
            release.set()
