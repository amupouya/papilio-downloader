from papilio_tasks.apps.events.publishers.jetstream import publisher

from src.apps.telegram_ui.deliveries.domain.models.events import (
    TelegramMessageExpiry,
)
from src.apps.telegram_ui.deliveries.infra.broker.config import BrokerConfig

file_expired = publisher(
    TelegramMessageExpiry,
    subject=BrokerConfig.expiry_subject,
    stream=BrokerConfig.expiry_stream,
    outbox_key=BrokerConfig.expiry_subject,
)
