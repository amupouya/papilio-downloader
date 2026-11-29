from dishka import FromDishka
from faststream import AckPolicy
from papilio_tasks.apps.events.routers.nats import NatsRouter

from src.apps.telegram.connections.bots.app.interfaces.registration import (
    IBotRegistrationPipeline,
)
from src.apps.telegram.connections.bots.domain.dtos.registration import (
    BotRegistrationRequested,
)
from src.apps.telegram.connections.bots.infra.broker.config import BrokerConfig
from src.apps.telegram.connections.bots.infra.broker.publishers import (
    registration_requested,
)

router = NatsRouter()


@router.subscriber(
    publisher=registration_requested,
    durable=BrokerConfig.registration_durable,
    pull_sub=True,
    no_reply=True,
    ack_policy=AckPolicy.NACK_ON_ERROR,
)
async def verify(
    event: BotRegistrationRequested,
    *,
    registrations: FromDishka[IBotRegistrationPipeline],
) -> None:
    """Verify a stored registration using its credential from PostgreSQL."""
    await registrations.verify(event.id)
