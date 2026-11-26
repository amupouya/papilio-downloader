from dishka import FromDishka
from papilio_tasks.apps.events.routers.nats import NatsRouter

from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobRunner,
)
from src.apps.core.downloader.handler.domain.dtos.requests import DownloadReady
from src.apps.core.downloader.handler.infra.broker.config import BrokerConfig
from src.apps.core.downloader.handler.infra.broker.publishers import (
    download_ready,
)

router = NatsRouter()


@router.subscriber(
    publisher=download_ready,
    durable=BrokerConfig.durable,
    pull_sub=True,
)
async def store_download(
    event: DownloadReady, *, runner: FromDishka[IDownloadJobRunner]
) -> None:
    """Run the committed download identified by a JetStream event."""
    await runner.run(event.download_id)
