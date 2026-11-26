from enum import StrEnum


class DownloadStatus(StrEnum):
    READY = "ready"
    RUNNING = "running"
    UNKNOWN = "unknown"
    STORED = "stored"
    PARTIAL = "partial"
    FAILED = "failed"
    CANCELLED = "cancelled"

    @classmethod
    def from_outcome(
        cls, *, stored: int, total: int, failure: str | None
    ) -> "DownloadStatus":
        if not stored:
            return cls.FAILED
        if stored != total or failure is not None:
            return cls.PARTIAL
        return cls.STORED
