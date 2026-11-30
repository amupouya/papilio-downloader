from faststream.nats import JStream
from nats.js.api import RetentionPolicy


class BrokerConfig:
    expiry_subject = "telegram.deliveries.expire.v1"
    expiry_durable = "telegram-file-expiry"
    expiry_stream = JStream(
        "PAPILIO_TELEGRAM_EXPIRATIONS",
        subjects=[expiry_subject],
        retention=RetentionPolicy.WORK_QUEUE,
        max_age=172_800,
    )
    delivery_schedule = [
        {
            "schedule_id": "telegram-deliveries",
            "interval": 3,
            "kwargs": {"limit": 8},
        },
    ]
