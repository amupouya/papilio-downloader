from faststream.nats import JStream
from nats.js.api import RetentionPolicy


class BrokerConfig:
    registration_subject = "telegram.bots.registration.requested.v1"
    registration_durable = "telegram-bot-registration"
    registrations = JStream(
        "PAPILIO_TELEGRAM_BOT_REGISTRATIONS",
        subjects=[registration_subject],
        retention=RetentionPolicy.WORK_QUEUE,
    )
    observation_schedule = [
        {
            "schedule_id": "telegram-bot-health",
            "interval": 60,
            "kwargs": {"limit": 64},
        }
    ]
