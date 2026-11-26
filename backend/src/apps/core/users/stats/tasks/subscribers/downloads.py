from dishka import FromDishka
from faststream import AckPolicy
from papilio_tasks.apps.events.routers.nats import NatsRouter

from src.apps.core.users.stats.app.interfaces.commands import (
    IConfirmedDownloads,
)
from src.apps.core.users.stats.domain.dtos.downloads import ConfirmedDownload
from src.apps.core.users.stats.infra.broker.config import BrokerConfig
from src.apps.core.users.stats.infra.broker.publishers import (
    download_confirmed,
)

router = NatsRouter()


@router.subscriber(
    publisher=download_confirmed,
    durable=BrokerConfig.durable,
    pull_sub=True,
    ack_policy=AckPolicy.NACK_ON_ERROR,
)
async def record_download(
    event: ConfirmedDownload, *, stats: FromDishka[IConfirmedDownloads]
) -> None:
    """Record a confirmed download in the user's totals and channel reports."""
    await stats.record(event)
