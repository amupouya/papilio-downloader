from anyio.streams.buffered import BufferedByteReceiveStream
from papilio.core.config import StorageConfig

from src.apps.core.downloader.download.domain.results.files import (
    DownloadStored,
)
from src.apps.core.downloader.download.domain.results.selections import (
    BorrowedFile,
)
from src.apps.core.downloader.download.infra.storage.mappers import (
    DownloadUploadMapper,
)
from src.apps.core.downloader.download.infra.storage.streams import (
    DownloadChunks,
)
from src.apps.core.storage.files.app.interfaces.uploads import IFileUpload
from src.apps.core.storage.files.domain.dtos.uploads import FileUpload
from src.shared.media.results import MediaAsset, MediaBody


class DownloadFileStorage:
    def __init__(self, uploads: IFileUpload, settings: StorageConfig) -> None:
        self.uploads = uploads
        self.settings = settings

    async def store(
        self, position: int, asset: MediaAsset, body: MediaBody
    ) -> DownloadStored:
        """Pipe original bytes into the existing storage operation.

        Args:
            position: One-based position in the selected collection.
            asset: Source metadata describing the selected body.
            body: Borrowed original stream, open for this operation.
        Returns:
            A committed logical file ID and the confirmed original byte count.
        Raises:
            MediaSourceError: The source is empty or incomplete.
            Exception: Storage failed to stage, publish or commit the file.
        """
        saved = await self._store(
            position, body, DownloadUploadMapper.upload(asset)
        )
        return saved

    async def store_borrowed(
        self, position: int, source: BorrowedFile
    ) -> DownloadStored:
        """Store a classified direct response without reopening its URL."""
        data = FileUpload(
            original_name=source.filename, mime_type=source.mime_type
        )
        saved = await self._store(position, source.body, data)
        return saved

    async def _store(
        self, position: int, body: MediaBody, data: FileUpload
    ) -> DownloadStored:
        chunks = DownloadChunks(body)
        async with BufferedByteReceiveStream(chunks) as source:
            saved = await self.uploads.upload(
                source,
                data,
                max_bytes=self.settings.max_file_size,
            )
        return DownloadStored(position, saved.file.id, chunks.size_bytes)
