from anyio.abc import ByteReceiveStream

from src.apps.core.storage.files.app.helper.mappers import ContentMapper
from src.apps.core.storage.files.app.interfaces.multipart import IS3Multipart
from src.apps.core.storage.files.app.interfaces.progress import (
    IFileTransferObserver,
)
from src.apps.core.storage.files.app.interfaces.uploads import (
    IFileRegistrationService,
    IFileUpload,
)
from src.apps.core.storage.files.domain.dtos.uploads import FileUpload
from src.apps.core.storage.files.domain.models.uploads import FileUploadResult


class StreamingFileUpload:
    def __init__(
        self,
        staged: IFileUpload,
        multipart: IS3Multipart,
        execution: IFileRegistrationService,
    ) -> None:
        self.staged = staged
        self.multipart = multipart
        self.execution = execution

    async def upload(
        self,
        source: ByteReceiveStream,
        data: FileUpload,
        *,
        max_bytes: int,
        observer: IFileTransferObserver,
    ) -> FileUploadResult:
        """Overlap reads with encrypted S3 part writes.

        Args:
            source: Borrowed byte stream.
            data: Validated file name and MIME type.
            max_bytes: Upper bound on original bytes.
            observer: Receiver of original and stored byte counts.
        Returns:
            The committed logical file and its authenticated URL.
        Raises:
            Exception: The source, destination or final registration failed.
        """
        connection = await self.execution.streaming_connection()
        if connection is None:
            result = await self.staged.upload(
                source, data, max_bytes=max_bytes, observer=observer
            )
            outcome = result

        else:
            published = None
            async with self.multipart.prepare(
                source,
                connection.config,
                max_bytes=max_bytes,
                observer=observer,
            ) as prepared:
                content = prepared.content
                if not await self.execution.exists(content.fingerprint):
                    await prepared.complete()
                    published = ContentMapper.s3(
                        content, connection, content.storage_key
                    )
            result = await self.execution.complete(
                data, fingerprint=content.fingerprint, published=published
            )
            outcome = result
        return outcome
