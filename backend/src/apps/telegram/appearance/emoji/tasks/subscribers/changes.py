from dishka import FromDishka
from faststream import AckPolicy
from faststream.exceptions import NackMessage
from papilio_tasks.apps.events.routers.nats import NatsRouter

from src.apps.telegram.appearance.emoji.app.interfaces.changes import (
    IEmojiChangePipeline,
)
from src.apps.telegram.appearance.emoji.domain.models.events import (
    EmojiChangeRequested,
)
from src.apps.telegram.appearance.emoji.infra.broker.config import BrokerConfig
from src.apps.telegram.appearance.emoji.infra.broker.publishers import (
    emoji_change_requested,
)

router = NatsRouter()


@router.subscriber(
    publisher=emoji_change_requested,
    durable=BrokerConfig.durable,
    config=BrokerConfig.consumer,
    pull_sub=True,
    no_reply=True,
    ack_policy=AckPolicy.NACK_ON_ERROR,
)
async def apply(
    event: EmojiChangeRequested, *, pipeline: FromDishka[IEmojiChangePipeline]
) -> None:
    """Execute the durable emoji intent or recheck a prior claim."""
    retry_later = await pipeline.apply(event.id)
    if retry_later:
        raise NackMessage(delay=BrokerConfig.retry_delay)
