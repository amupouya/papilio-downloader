from papilio_tasks.apps.events.publishers.jetstream import publisher

from src.apps.core.downloader.links.domain.results.targets import LinkTarget
from src.apps.core.downloader.links.infra.broker.config import BrokerConfig

link_resolved = publisher(
    LinkTarget,
    subject=BrokerConfig.resolved_subject,
    stream=BrokerConfig.stream,
    name=BrokerConfig.resolved_subject,
)
