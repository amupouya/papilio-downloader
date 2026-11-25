from faststream.nats import JStream
from nats.js.api import RetentionPolicy


class BrokerConfig:
    ready_subject = "downloader.jobs.ready.v1"
    durable = "download-storage"
    stream = JStream(
        "PAPILIO_DOWNLOAD_JOBS",
        subjects=[ready_subject],
        retention=RetentionPolicy.WORK_QUEUE,
    )
