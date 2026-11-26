from faststream.nats import JStream
from nats.js.api import RetentionPolicy


class BrokerConfig:
    confirmed_subject = "downloader.deliveries.confirmed.v1"
    durable = "confirmed-download-stats"
    stream = JStream(
        "PAPILIO_CONFIRMED_DOWNLOADS",
        subjects=[confirmed_subject],
        retention=RetentionPolicy.WORK_QUEUE,
    )
