from functools import partial

from anyio.streams.buffered import BufferedByteReceiveStream
from papilio.core.config import StorageConfig

from src.apps.core.downloader.download.app.interfaces.handoff import (
    IFileHandoff,
)
from src.apps.core.downloader.download.domain.models.files import (
    DownloadStored,
)
from src.apps.core.downloader.download.domain.models.selections import (
    BorrowedFile,
)
from src.apps.core.downloader.process.app.interfaces.progress import (
    IProcessObserver,
)
from src.apps.core.media.conversion.app.interfaces.files import (
    IFormatConverter,
)
from src.apps.core.media.formats.domain.enums.format import OutputFormat
from src.apps.core.media.inspection.app.helper.files import MediaDescriptors
from src.apps.core.storage.files.app.interfaces.uploads import IFileUpload
from src.apps.core.storage.files.domain.dtos.uploads import FileUpload
from src.shared.media.chunks import CheckedMediaChunks
from src.shared.media.results import MediaAsset, MediaBody


class DownloadFileStorage:
    def __init__(
        self,
        uploads: IFileUpload,
        settings: StorageConfig,
        handoff: IFileHandoff,
        formats: IFormatConverter,
        progress: IProcessObserver,
    ) -> None:
        self.uploads = uploads
        self.settings = settings
        self.handoff = handoff
        self.formats = formats
        self.progress = progress

    async def store_asset(
        self,
        position: int,
        asset: MediaAsset,
        body: MediaBody,
        *,
        download_id: int | None = None,
        output_format: OutputFormat = OutputFormat.ORIGINAL,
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
        description = MediaDescriptors.describe(
            asset, media_type=body.media_type
        )
        data = FileUpload(
            original_name=description.name, mime_type=description.mime_type
        )
        saved = await self._store_output(
            position,
            body,
            data,
            output_format,
            download_id=download_id,
            resolution=description.resolution,
        )
        return saved

    async def store_borrowed(
        self,
        position: int,
        file: BorrowedFile,
        *,
        download_id: int | None = None,
        output_format: OutputFormat = OutputFormat.ORIGINAL,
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
        saved = await self._store_output(
            position, file.body, data, output_format, download_id=download_id
        )
        return saved

    async def _store_output(
        self,
        position: int,
        body: MediaBody,
        data: FileUpload,
        output_format: OutputFormat,
        *,
        download_id: int | None,
        resolution: int | None = None,
    ) -> DownloadStored:
        on_conversion = (
            partial(self.progress.converting, download_id, position)
            if download_id is not None
            else None
        )
        async with self.formats.open(
            data.original_name,
            data.mime_type,
            body,
            output_format,
            resolution=resolution,
            on_conversion=on_conversion,
        ) as formatted:
            output = FileUpload(
                original_name=formatted.filename,
                mime_type=formatted.mime_type,
            )
            result = await self._store(
                position, formatted.body, output, download_id=download_id
            )
        return result

    async def _store(
        self,
        position: int,
        body: MediaBody,
        data: FileUpload,
        *,
        download_id: int | None = None,
    ) -> DownloadStored:
        chunks = CheckedMediaChunks(body)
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
