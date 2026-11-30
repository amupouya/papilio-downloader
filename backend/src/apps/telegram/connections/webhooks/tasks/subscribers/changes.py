from dishka import FromDishka
from faststream import AckPolicy
from faststream.exceptions import NackMessage
from papilio_tasks.apps.events.routers.nats import NatsRouter

from src.apps.telegram.connections.webhooks.app.interfaces.changes import (
    IWebhookChangePipeline,
)
from src.apps.telegram.connections.webhooks.domain.models.events import (
    WebhookChangeRequested,
)
from src.apps.telegram.connections.webhooks.infra.broker.config import (
    BrokerConfig,
)
from src.apps.telegram.connections.webhooks.infra.broker.publishers import (
    webhook_change_requested,
)

router = NatsRouter()


@router.subscriber(
    publisher=webhook_change_requested,
    durable=BrokerConfig.durable,
    config=BrokerConfig.consumer,
    pull_sub=True,
    no_reply=True,
    ack_policy=AckPolicy.NACK_ON_ERROR,
)
async def apply(
    event: WebhookChangeRequested,
    *,
    pipeline: FromDishka[IWebhookChangePipeline],
) -> None:
    """Apply the stored change once or check a prior claim after a delay."""
    retry_later = await pipeline.apply(event.id)
    if retry_later:
        raise NackMessage(delay=BrokerConfig.retry_delay)
