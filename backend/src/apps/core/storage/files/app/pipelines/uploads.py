"""Coordinate encrypted staging, scoped SQL and the selected file adapter."""

from collections.abc import Awaitable, Callable

from anyio.abc import ByteReceiveStream

from src.apps.core.storage.configs.domain.enums.backends import StorageBackend
from src.apps.core.storage.files.app.helper.mappers import ContentMapper
from src.apps.core.storage.files.app.interfaces.local import ILocalFileStorage
from src.apps.core.storage.files.app.interfaces.progress import (
    IFileTransferObserver,
)
from src.apps.core.storage.files.app.interfaces.s3 import IS3FileStorage
from src.apps.core.storage.files.app.interfaces.uploads import (
    IFileRegistrationService,
    IFileStager,
)
from src.apps.core.storage.files.domain.dtos.uploads import FileUpload
from src.apps.core.storage.files.domain.models.db import FileContentModel
from src.apps.core.storage.files.domain.models.staging import StagedFile
from src.apps.core.storage.files.domain.models.uploads import (
    FileUploadDestination,
    FileUploadResult,
)


class FileUploadPipeline:
    def __init__(
        self,
        stager: IFileStager,
        local: ILocalFileStorage,
        s3: IS3FileStorage,
        execution: IFileRegistrationService,
    ) -> None:
        self.stager = stager
        self.local = local
        self.s3 = s3
        self.execution = execution

    async def upload(
        self,
        source: ByteReceiveStream,
        data: FileUpload,
        *,
        max_bytes: int,
        observer: IFileTransferObserver | None = None,
        validator: Callable[[ByteReceiveStream], Awaitable[None]]
        | None = None,
    ) -> FileUploadResult:
        """Encrypt, publish and register a logical file in separate phases."""
        async with self.stager.stage(
            source, max_bytes=max_bytes, observer=observer
        ) as staged:
            if validator is not None:
                async with self.stager.open(staged) as clear:
                    await validator(clear)
            destination = await self.execution.prepare(staged.fingerprint)
            published = (
                await self._publish(staged, destination)
                if destination is not None
                else None
            )
            result = await self.execution.complete(
                data, fingerprint=staged.fingerprint, published=published
            )

        return result

    async def _publish(
        self, staged: StagedFile, destination: FileUploadDestination
    ) -> FileContentModel | None:
        connection = destination.s3_connection
        if connection is None:
            path = await self.local.save_if_absent(staged)
            if path is None:
                result = None
            else:
                result = FileContentModel(
                    sha256=staged.sha256,
                    nonce=staged.nonce,
                    fingerprint=staged.fingerprint,
                    size_bytes=staged.size_bytes,
                    backend=StorageBackend.LOCAL,
                    storage_key=str(path),
                )

        else:
            config = connection.config
            key = await self.s3.save_if_absent(
                staged,
                config,
                storage_key=staged.storage_key,
            )
            if key is None:
                result = None
            else:
                result = ContentMapper.s3(staged, connection, key)
        return result
