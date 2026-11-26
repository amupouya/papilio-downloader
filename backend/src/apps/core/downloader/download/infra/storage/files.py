from anyio.streams.buffered import BufferedByteReceiveStream
from papilio.core.config import StorageConfig

from src.apps.core.downloader.download.app.interfaces.handoff import (
    IFileHandoff,
)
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
    def __init__(
        self,
        uploads: IFileUpload,
        settings: StorageConfig,
        handoff: IFileHandoff,
    ) -> None:
        self.uploads = uploads
        self.settings = settings
        self.handoff = handoff

    async def store_asset(
        self,
        position: int,
        asset: MediaAsset,
        body: MediaBody,
        *,
        download_id: int | None = None,
    ) -> DownloadStored:
        """Write an open asset body through the native storage operation.

        Args:
            position: One-based position in the selected collection.
            asset: Provider metadata for naming the stored file.
            body: Byte stream borrowed from its caller.
            download_id: Owning job when a queued upload is needed.
        Returns:
            The stored file ID and original byte count.
        Raises:
            MediaSourceError: The original file is empty or incomplete.
            Exception: Native storage staging, publication or SQL failed.
        """
        data = DownloadUploadMapper.upload(asset)
        saved = await self._store(
            position, body, data, download_id=download_id
        )
        return saved

    async def store_borrowed(
        self,
        position: int,
        file: BorrowedFile,
        *,
        download_id: int | None = None,
    ) -> DownloadStored:
        """Write a caller-owned source while keeping its name and MIME type.

        Args:
            position: One-based position in the selected collection.
            file: Named source body already open in the caller's scope.
            download_id: Owning job when a queued upload is needed.
        Returns:
            The stored file ID and original byte count.
        Raises:
            MediaSourceError: The original file is empty or incomplete.
            Exception: Native storage staging, publication or SQL failed.
        """
        data = FileUpload(
            original_name=file.filename, mime_type=file.mime_type
        )
        saved = await self._store(
            position, file.body, data, download_id=download_id
        )
        return saved

    async def _store(
        self,
        position: int,
        body: MediaBody,
        data: FileUpload,
        *,
        download_id: int | None = None,
    ) -> DownloadStored:
        chunks = DownloadChunks(body)
        async with BufferedByteReceiveStream(chunks) as source:
            if download_id is not None:
                file_id = await self.handoff.send(
                    download_id,
                    position,
                    source,
                    data,
                    total_bytes=body.size_bytes,
                )
            else:
                saved = await self.uploads.upload(
                    source, data, max_bytes=self.settings.max_file_size
                )
                file_id = saved.file.id
        return DownloadStored(position, file_id, chunks.size_bytes)
