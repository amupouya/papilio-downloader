from enum import StrEnum


class DeliveryStatus(StrEnum):
    WAITING = "waiting"
    SENDING = "sending"
    SENT = "sent"
    PARTIAL = "partial"
    EMPTY = "empty"
    FAILED = "failed"
    UNKNOWN = "unknown"
