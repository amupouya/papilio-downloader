from anyio.abc import ByteReceiveStream
from papilio.core.config import StorageConfig

from src.apps.core.downloader.download.domain.dtos.transfers import (
    UploadTransfer,
)
from src.apps.core.downloader.process.app.interfaces.progress import (
    IProcessObserver,
)
from src.apps.core.storage.files.app.interfaces.uploads import (
    IStreamingFileUpload,
)


class ReceivedUpload:
    def __init__(
        self,
        storage: IStreamingFileUpload,
        settings: StorageConfig,
        process: IProcessObserver,
    ) -> None:
        self.storage = storage
        self.settings = settings
        self.process = process

    async def store(
        self, transfer: UploadTransfer, source: ByteReceiveStream
    ) -> int:
        """Store a queued file and report progress until the commit.

        Args:
            transfer: Typed job, position and logical file metadata.
            source: Live byte input borrowed from the transport.
        Returns:
            The registered file ID, after the storage transaction commits.
        Raises:
            Exception: Storage or source I/O failed before confirmation.
        """
        observer = await self.process.watch(
            transfer.download_id, transfer.position, transfer.total_bytes
        )
        try:
            saved = await self.storage.upload(
                source,
                transfer.data,
                max_bytes=self.settings.max_file_size,
                observer=observer,
            )
        finally:
            await self.process.clear(transfer.download_id)
        return saved.file.id
