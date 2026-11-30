from dishka import FromDishka
from faststream import AckPolicy
from faststream.nats import NatsBroker
from papilio_tasks.apps.events.routers.nats import NatsRouter

from src.apps.core.downloader.download.app.interfaces.uploads import (
    IReceivedUpload,
)
from src.apps.core.downloader.download.domain.dtos.transfers import (
    UploadReceipt,
)
from src.apps.core.downloader.download.domain.models.events import (
    UploadTransfer,
)
from src.apps.core.downloader.download.infra.broker.config import BrokerConfig
from src.apps.core.downloader.download.infra.broker.sources import (
    RemoteFileStream,
)
from src.apps.core.downloader.download.infra.broker.transfers import (
    upload_ready,
)

router = NatsRouter()


@router.subscriber(
    publisher=upload_ready,
    durable=BrokerConfig.upload_consumer.durable_name,
    config=BrokerConfig.upload_consumer,
    pull_sub=True,
    no_reply=True,
    ack_policy=AckPolicy.REJECT_ON_ERROR,
)
async def upload_file(
    event: UploadTransfer,
    *,
    uploads: FromDishka[IReceivedUpload],
    broker: FromDishka[NatsBroker | None],
) -> None:
    """Consume one live handoff; report only a committed storage identity."""
    if broker is None:
        raise RuntimeError("File handoff requires the download worker")
    client = broker.connection
    file_id = None
    try:
        async with RemoteFileStream(client, event.inbox) as source:
            file_id = await uploads.store(event, source)
    finally:
        await client.publish(
            f"{event.inbox}.result",
            UploadReceipt(file_id=file_id).model_dump_json().encode(),
        )
