from papilio_tasks.apps.events.publishers.jetstream import publisher

from src.apps.telegram.appearance.emoji.domain.models.events import (
    EmojiChangeRequested,
)
from src.apps.telegram.appearance.emoji.infra.broker.config import BrokerConfig

emoji_change_requested = publisher(
    EmojiChangeRequested,
    stream=BrokerConfig.stream,
    subject=BrokerConfig.subject,
    name=BrokerConfig.subject,
    outbox_key=BrokerConfig.subject,
)
