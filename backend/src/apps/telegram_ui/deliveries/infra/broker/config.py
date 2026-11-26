class BrokerConfig:
    delivery_schedule = [
        {
            "schedule_id": "telegram-deliveries",
            "interval": 6,
            "kwargs": {"limit": 8},
        },
    ]
