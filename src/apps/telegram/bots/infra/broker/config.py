class BrokerConfig:
    observation_schedule = [
        {
            "schedule_id": "telegram-bot-health",
            "interval": 60,
            "kwargs": {"limit": 64},
        }
    ]
