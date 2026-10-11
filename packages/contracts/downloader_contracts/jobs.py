"""Stable job status values exposed to the Telegram gateway."""

from enum import StrEnum


class JobStatus(StrEnum):
    ACCEPTED = "accepted"
    PLANNING = "planning"
    QUEUED = "queued"
    DOWNLOADING = "downloading"
    DELIVERING = "delivering"
    DELIVERY_UNKNOWN = "delivery_unknown"
    COMPLETED = "completed"
    PARTIAL = "partial"
    FAILED = "failed"
    CANCELLED = "cancelled"
