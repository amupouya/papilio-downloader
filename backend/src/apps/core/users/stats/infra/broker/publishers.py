from papilio_tasks.apps.events.publishers.jetstream import publisher

from src.apps.core.users.stats.domain.dtos.downloads import ConfirmedDownload
from src.apps.core.users.stats.infra.broker.config import BrokerConfig

download_confirmed = publisher(
    ConfirmedDownload,
    subject=BrokerConfig.confirmed_subject,
    stream=BrokerConfig.stream,
    name=BrokerConfig.confirmed_subject,
    outbox_key=BrokerConfig.confirmed_subject,
)
