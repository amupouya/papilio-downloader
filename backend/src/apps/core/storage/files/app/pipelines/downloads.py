"""Resolve file metadata, then stream outside its SQL request."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

from dishka import AsyncContainer
from papilio.infra.scopes import Inject, request_scoped

from src.apps.core.storage.configs.domain.enums.backends import StorageBackend
from src.apps.core.storage.files.app.interfaces.downloads import (
    IStoredFileReader,
)
from src.apps.core.storage.files.app.interfaces.local import ILocalFileStorage
from src.apps.core.storage.files.app.interfaces.s3 import IS3FileStorage
from src.apps.core.storage.files.app.interfaces.services import (
    IFileContentService,
    IFileService,
)
from src.apps.core.storage.files.app.validators.downloads import (
    FileDownloadValidation,
)
from src.apps.core.storage.files.domain.models.downloads import (
    FileDownload,
    FileDownloadMetadata,
    PreparedFileDownload,
)
from src.apps.core.storage.providers.app.interfaces.services import (
    IStorageProviderConfigService,
)


class FileDownloadPipeline:
    def __init__(
        self,
        container: AsyncContainer,
        local: ILocalFileStorage,
        s3: IS3FileStorage,
        read_stored: IStoredFileReader,
    ) -> None:
        """Bind preparation and the database-independent local/S3 adapters.

        Args:
            container: APP source for short SQL phases.
            local: Existing APP adapter for recorded-path byte streams.
            s3: Existing APP adapter for scoped native S3 byte streams.
            read_stored: Restore and check the stored bytes as a stream.
        Returns:
            None. No request/session/stream is retained between calls.
        """
        self.container = container
        self.local = local
        self.s3 = s3
        self.read_stored = read_stored

    @asynccontextmanager
    async def open(self, id: int) -> AsyncGenerator[FileDownload]:
        """Resolve the recorded location before opening its scoped byte stream.

        Args:
            id: Authorized internal logical file identity, not a public path.
        Returns:
            Async context yielding recorded metadata and a native byte stream.
            Original names, MIME type and size come from records. The stream
            restores bytes and verifies the stored hash without buffering the
            file. Native context exit closes the
            stream on normal completion, consumer failure and cancellation.
        Raises:
            Exception: Metadata/configuration and local/S3 errors propagate;
                no records, current settings or physical bytes are modified.
        """
        prepared = await self._prepare(id)
        metadata = prepared.metadata
        if prepared.s3_config is None:
            stream = self.local.open(Path(metadata.storage_key))
        else:
            stream = self.s3.open(
                prepared.s3_config, storage_key=metadata.storage_key
            )
        async with stream as source:
            async with self.read_stored(
                source,
                size_bytes=metadata.size_bytes,
                expected_sha256=metadata.sha256,
                nonce=metadata.nonce,
            ) as clear:
                yield FileDownload(metadata, clear)

    @request_scoped
    async def _prepare(
        self,
        id: int,
        *,
        files: IFileService = Inject(),
        contents: IFileContentService = Inject(),
        providers: IStorageProviderConfigService = Inject(),
    ) -> PreparedFileDownload:
        """Read a logical file and its original content location.

        Args:
            id: Authorized internal logical file identity.
            files: Native request-owned logical record service.
            contents: Content service sharing the same short native request.
            providers: Configuration service for the recorded S3 connection.
        Returns:
            Materialized metadata and S3 configuration if needed; no stream,
            session or lazy record escapes. Current upload settings are unused.
        Raises:
            NotFoundException: A file/content record or original provider
                configuration is absent.
            ValidationException: Recorded S3 location/configuration is invalid.
        """
        file = await files.get_by_id(id)
        content = await contents.get_by_id(file.content_id)
        metadata = FileDownloadMetadata(
            file_id=file.id,
            original_name=file.original_name,
            mime_type=file.mime_type,
            size_bytes=content.size_bytes,
            sha256=content.sha256,
            nonce=content.nonce,
            storage_key=content.storage_key,
        )
        config = None
        if content.backend is StorageBackend.S3:
            provider_id = FileDownloadValidation.s3_provider_id(
                content.provider_id
            )
            connection = await providers.get_connection(provider_id)
            config = FileDownloadValidation.s3_configuration(
                content, connection.config
            )
        prepared = PreparedFileDownload(metadata=metadata, s3_config=config)
        return prepared
