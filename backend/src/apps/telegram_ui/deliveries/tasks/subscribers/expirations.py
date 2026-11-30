from dishka import FromDishka
from faststream import AckPolicy
from faststream.exceptions import NackMessage
from papilio_tasks.apps.events.routers.nats import NatsRouter

from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramBots,
)
from src.apps.telegram_ui.deliveries.app.interfaces.expirations import (
    ITelegramMessageRemoval,
)
from src.apps.telegram_ui.deliveries.domain.models.events import (
    TelegramMessageExpiry,
)
from src.apps.telegram_ui.deliveries.infra.broker.config import BrokerConfig
from src.apps.telegram_ui.deliveries.infra.broker.publishers import (
    file_expired,
)

router = NatsRouter()


@router.subscriber(
    publisher=file_expired,
    durable=BrokerConfig.expiry_durable,
    pull_sub=True,
    no_reply=True,
    ack_policy=AckPolicy.NACK_ON_ERROR,
)
async def expire_file(
    event: TelegramMessageExpiry,
    *,
    bots: FromDishka[ITelegramBots],
    removal: FromDishka[ITelegramMessageRemoval],
) -> None:
    """Remove the expired file message without modifying storage or stats."""
    access = await bots.find_access(event.bot_id)
    if access is not None:
        retry_after = await removal.delete(event, access)
        if retry_after is not None:
            raise NackMessage(delay=retry_after)
