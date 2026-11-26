from datetime import UTC, datetime
from time import monotonic

from anyio import Lock

from src.apps.core.downloader.process.app.interfaces.progress import (
    IProcessSamples,
)
from src.apps.core.downloader.process.domain.results.samples import (
    TransferProgress,
)
from src.apps.core.downloader.process.domain.timing import TransferTiming


class TransferMeter:
    def __init__(
        self,
        samples: IProcessSamples,
        download_id: int,
        position: int,
        total_bytes: int | None,
    ) -> None:
        self.samples = samples
        self.download_id = download_id
        self.position = position
        self.total_bytes = total_bytes
        self.received_bytes = 0
        self.uploaded_bytes = 0
        self.download_rate: float | None = None
        self.upload_rate: float | None = None
        self._lock = Lock()
        self._sample_at = self._download_at = self._upload_at = monotonic()

    async def received(self, size: int) -> None:
        """Observe original bytes read from the source.

        Args:
            size: Additional bytes read.
        Returns:
            None.
        """
        now = monotonic()
        elapsed = now - self._download_at
        self.received_bytes += size
        self.download_rate = self._smooth(self.download_rate, size, elapsed)
        self._download_at = now
        if now - self._sample_at >= TransferTiming.sample_interval:
            await self.flush()

    async def uploaded(self, size: int) -> None:
        """Observe bytes accepted by the target.

        Args:
            size: Additional bytes accepted by the target.
        Returns:
            None.
        """
        now = monotonic()
        first_upload = self.uploaded_bytes == 0
        self.uploaded_bytes += size
        self.upload_rate = self._smooth(
            self.upload_rate, size, now - self._upload_at
        )
        self._upload_at = now
        if (
            first_upload
            or now - self._sample_at >= TransferTiming.sample_interval
        ):
            await self.flush()

    async def source_finished(self) -> None:
        """Record the actual total once the source reaches verified EOF.

        Returns:
            None after sampling the final original byte count.
        """
        self.total_bytes = self.received_bytes
        await self.flush()

    async def flush(self) -> None:
        """Record the current snapshot independently of the job transaction.

        Returns:
            None after publishing the latest measurements to the sample store.
        """
        async with self._lock:
            self._sample_at = monotonic()
            await self.samples.save(
                self.download_id,
                TransferProgress(
                    position=self.position,
                    total_bytes=self.total_bytes,
                    received_bytes=self.received_bytes,
                    uploaded_bytes=self.uploaded_bytes,
                    download_rate=self.download_rate,
                    upload_rate=self.upload_rate,
                    observed_at=datetime.now(UTC),
                ),
                ttl=TransferTiming.retention,
            )

    @staticmethod
    def _smooth(previous: float | None, size: int, elapsed: float) -> float:
        rate = size / max(elapsed, 1e-6)
        return rate if previous is None else (previous * 0.8 + rate * 0.2)


class ProcessObserver:
    def __init__(self, samples: IProcessSamples) -> None:
        self.samples = samples

    async def watch(
        self, download_id: int, position: int, total_bytes: int | None
    ) -> TransferMeter:
        """Start a fresh sample for the file at its ordered position.

        Args:
            download_id: Job owning this transfer.
            position: One-based current file position.
            total_bytes: Expected original length, or None if unknown.
        Returns:
            The observer owned by this transfer.
        """
        meter = TransferMeter(self.samples, download_id, position, total_bytes)
        await meter.flush()
        return meter

    async def clear(self, download_id: int) -> None:
        """Drop the completed file's live estimate from this job.

        Args:
            download_id: Job whose current transfer stopped.
        Returns:
            None.
        """
        await self.samples.delete(download_id)
