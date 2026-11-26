from anyio.streams.buffered import BufferedByteReceiveStream
from papilio.core.config import StorageConfig

from src.apps.core.downloader.download.domain.results.files import (
    DownloadFailed,
    DownloadItem,
    DownloadStored,
)
from src.apps.core.downloader.download.domain.results.selections import (
    DownloadFile,
)
from src.apps.core.downloader.download.infra.storage.mappers import (
    DownloadUploadMapper,
)
from src.apps.core.downloader.download.infra.storage.streams import (
    DownloadChunks,
)
from src.apps.core.downloader.media.app.interfaces.downloads import (
    IDownloaderMedia,
)
from src.apps.core.storage.files.app.interfaces.uploads import IFileUpload
from src.apps.core.storage.files.domain.dtos.uploads import FileUpload
from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaBody


class DownloadFileStorage:
    def __init__(
        self,
        media: IDownloaderMedia,
        uploads: IFileUpload,
        settings: StorageConfig,
    ) -> None:
        self.media = media
        self.uploads = uploads
        self.settings = settings

    async def store(self, position: int, file: DownloadFile) -> DownloadItem:
        """Pipe original bytes into the existing storage operation.

        Args:
            position: One-based position in the selected collection.
            file: Original asset or a stream borrowed from the source.
        Returns:
            A committed file reference or a definite source failure.
        Raises:
            Exception: Storage failed to stage, publish or commit the file.
        """
        try:
            saved = await self._transfer(position, file)
        except MediaSourceError as error:
            return DownloadFailed(position, str(error))
        return saved

    async def _transfer(
        self, position: int, file: DownloadFile
    ) -> DownloadStored:
        if file.kind == "borrowed":
            data = FileUpload(
                original_name=file.filename, mime_type=file.mime_type
            )
            saved = await self._store(position, file.body, data)
            return saved
        data = DownloadUploadMapper.upload(file.asset)
        async with self.media.open(file.asset) as body:
            saved = await self._store(position, body, data)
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
