from papilio_tasks.apps.events.publishers.jetstream import publisher

from src.apps.telegram.connections.webhooks.domain.models.events import (
    WebhookChangeRequested,
)
from src.apps.telegram.connections.webhooks.infra.broker.config import (
    BrokerConfig,
)

webhook_change_requested = publisher(
    WebhookChangeRequested,
    subject=BrokerConfig.subject,
    stream=BrokerConfig.stream,
    name=BrokerConfig.subject,
    outbox_key=BrokerConfig.subject,
)
