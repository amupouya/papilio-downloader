from papilio_tasks.apps.events.publishers.jetstream import publisher

from src.apps.telegram.connections.bots.domain.dtos.registration import (
    BotRegistrationRequested,
)
from src.apps.telegram.connections.bots.infra.broker.config import BrokerConfig

registration_requested = publisher(
    BotRegistrationRequested,
    subject=BrokerConfig.registration_subject,
    stream=BrokerConfig.registrations,
    name=BrokerConfig.registration_subject,
    outbox_key=BrokerConfig.registration_subject,
)
