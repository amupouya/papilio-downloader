from faststream.nats import JStream
from nats.js.api import ConsumerConfig, RetentionPolicy


class BrokerConfig:
    upload_subject = "downloader.uploads.ready.v1"
    stream = JStream(
        "PAPILIO_DOWNLOAD_UPLOADS",
        subjects=[upload_subject],
        retention=RetentionPolicy.WORK_QUEUE,
        max_age=600,
    )
    upload_consumer = ConsumerConfig(
        durable_name="download-file-uploads",
        max_deliver=1,
    )
    chunk_bytes = 256 * 1024
    wait_seconds = 120
    owner_header = "Transfer-Owner"
    size_header = "Transfer-Size"
    status_header = "Transfer-Status"
