class BrokerConfig:
    delivery_schedule = [
        {
            "schedule_id": "telegram-deliveries",
            "interval": 3,
            "kwargs": {"limit": 8},
        },
    ]
