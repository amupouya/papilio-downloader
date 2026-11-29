from enum import StrEnum


class BotRegistrationStatus(StrEnum):
    QUEUED = "queued"
    CONFIRMED = "confirmed"
    FAILED = "failed"


class BotRegistrationError(StrEnum):
    REJECTED = "telegram_bot_rejected"
    UNCONFIRMED = "telegram_bot_unconfirmed"
