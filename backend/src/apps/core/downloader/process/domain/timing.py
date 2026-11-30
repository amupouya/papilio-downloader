from datetime import datetime, timedelta
from math import ceil

from src.apps.core.downloader.handler.domain.enums.status import DownloadStatus
from src.apps.core.downloader.process.domain.models.samples import (
    TransferProgress,
)


class TransferTiming:
    sample_interval = 1.0
    live_for = timedelta(seconds=15)
    retention = timedelta(minutes=1)

    @classmethod
    def is_live(cls, sample: TransferProgress, now: datetime) -> bool:
        """Check whether a snapshot still represents the live transfer."""
        deadline = sample.converting_until or sample.observed_at + cls.live_for
        return now <= deadline

    @staticmethod
    def smooth_rate(
        previous: float | None, size: int, elapsed: float
    ) -> float:
        """Blend the newest byte rate with the preceding observation."""
        rate = size / max(elapsed, 1e-6)
        return rate if previous is None else (previous * 0.8 + rate * 0.2)

    @classmethod
    def eta(
        cls, status: DownloadStatus, sample: TransferProgress | None
    ) -> int | None:
        """Return remaining seconds, or None until an estimate is known."""
        if sample is not None:
            result = cls.complete_in(sample)
        elif status in (DownloadStatus.STORED, DownloadStatus.PARTIAL):
            result = 0
        else:
            result = None
        return result

    @staticmethod
    def complete_in(sample: TransferProgress) -> int | None:
        """Estimate remaining seconds for the current file from both rates."""
        total = sample.total_bytes
        if total is None or sample.uploaded_bytes >= total:
            result = None
        else:
            download = TransferTiming._remaining(
                total - sample.received_bytes, sample.download_rate
            )
            upload = TransferTiming._remaining(
                total - sample.uploaded_bytes, sample.upload_rate
            )
            if download is None or upload is None:
                result = None
            else:
                result = ceil(max(download, upload))
        return result

    @staticmethod
    def _remaining(size: int, rate: float | None) -> float | None:
        return 0 if size <= 0 else (size / rate if rate and rate > 0 else None)
