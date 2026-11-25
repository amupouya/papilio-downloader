from enum import StrEnum


class DownloadStatus(StrEnum):
    READY = "ready"
    RUNNING = "running"
    STORED = "stored"
    PARTIAL = "partial"
    FAILED = "failed"
    CANCELLED = "cancelled"
