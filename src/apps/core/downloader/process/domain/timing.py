from datetime import datetime, timedelta
from math import ceil

from src.apps.core.downloader.process.domain.results.samples import (
    TransferProgress,
)


class TransferTiming:
    sample_interval = 1.0
    live_for = timedelta(seconds=15)
    retention = timedelta(minutes=1)

    @classmethod
    def is_live(cls, sample: TransferProgress, now: datetime) -> bool:
        """Check whether a snapshot still represents the live transfer."""
        return now - sample.observed_at <= cls.live_for

    @staticmethod
    def complete_in(sample: TransferProgress) -> int | None:
        """Estimate remaining seconds for the current file from both rates."""
        total = sample.total_bytes
        if total is None or sample.uploaded_bytes >= total:
            return None
        download = TransferTiming._remaining(
            total - sample.received_bytes, sample.download_rate
        )
        upload = TransferTiming._remaining(
            total - sample.uploaded_bytes, sample.upload_rate
        )
        if download is None or upload is None:
            return None
        return ceil(max(download, upload))

    @staticmethod
    def _remaining(size: int, rate: float | None) -> float | None:
        if size <= 0:
            return 0
        return size / rate if rate and rate > 0 else None
