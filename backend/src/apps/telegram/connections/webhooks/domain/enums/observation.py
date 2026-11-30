from enum import StrEnum


class WebhookObservationFailure(StrEnum):
    UNCONFIRMED = "telegram_webhook_unconfirmed"
    REJECTED = "telegram_webhook_rejected"
