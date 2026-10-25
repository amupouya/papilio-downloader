"""Stable job status values exposed to the Telegram gateway."""

from enum import StrEnum


class JobStatus(StrEnum):
    ACCEPTED = "accepted"
    PLANNING = "planning"
    QUEUED = "queued"
    DOWNLOADING = "downloading"
    DELIVERY_QUEUED = "delivery_queued"
    WAITING_TRANSFER = "waiting_transfer"
    DELIVERING = "delivering"
    DELIVERY_UNKNOWN = "delivery_unknown"
    COMPLETED = "completed"
    PARTIAL = "partial"
    FAILED = "failed"
    CANCELLED = "cancelled"
