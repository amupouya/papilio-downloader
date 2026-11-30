from datetime import UTC, datetime

from src.apps.core.downloader.handler.domain.enums.status import DownloadStatus
from src.apps.core.downloader.process.app.interfaces.progress import (
    IProcessSamples,
)
from src.apps.core.downloader.process.domain.models.samples import (
    TransferProgress,
)
from src.apps.core.downloader.process.domain.timing import TransferTiming


class LiveProgress:
    def __init__(self, samples: IProcessSamples) -> None:
        self.samples = samples

    async def find(
        self, download_id: int, status: DownloadStatus
    ) -> TransferProgress | None:
        """Return a recent observation only while the transfer is running."""
        result = None
        if status is DownloadStatus.RUNNING:
            sample = await self.samples.find(download_id)
            if sample is not None and TransferTiming.is_live(
                sample, datetime.now(UTC)
            ):
                result = sample
        return result
