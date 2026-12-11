from papilio_tasks.apps.events.publishers.jetstream import publisher

from src.downloads.events import DownloadReady
from src.downloads.queue_config import BrokerConfig

download_ready = publisher(
    DownloadReady,
    subject=BrokerConfig.ready_subject,
    stream=BrokerConfig.stream,
    name=BrokerConfig.ready_subject,
    # Drain download intents written by releases that used the relay.
    outbox_key=BrokerConfig.ready_subject,
)
