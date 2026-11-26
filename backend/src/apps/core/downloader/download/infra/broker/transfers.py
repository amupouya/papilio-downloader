from papilio_tasks.apps.events.publishers.jetstream import publisher

from src.apps.core.downloader.download.domain.dtos.transfers import (
    UploadTransfer,
)
from src.apps.core.downloader.download.infra.broker.config import BrokerConfig

upload_ready = publisher(
    UploadTransfer,
    subject=BrokerConfig.upload_subject,
    stream=BrokerConfig.stream,
    name=BrokerConfig.upload_subject,
)
