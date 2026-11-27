from faststream.nats import JStream
from nats.js.api import ConsumerConfig, RetentionPolicy


class BrokerConfig:
    subject = "telegram.emoji.changes.requested.v1"
    stream = JStream(
        "PAPILIO_TELEGRAM_EMOJI_CHANGES",
        subjects=[subject],
        retention=RetentionPolicy.WORK_QUEUE,
    )
    durable = "telegram-emoji-changes"
    consumer = ConsumerConfig(ack_wait=25)
    retry_delay = 15
