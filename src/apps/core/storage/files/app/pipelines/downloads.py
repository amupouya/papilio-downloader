"""Resolve file metadata, then stream outside its SQL request."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

from papilio.infra.db.transaction import active_transaction

from src.apps.core.storage.files.app.interfaces.downloads import (
    IFileDownloadExecution,
    IStoredFileReader,
)
from src.apps.core.storage.files.app.interfaces.local import ILocalFileStorage
from src.apps.core.storage.files.app.interfaces.s3 import IS3FileStorage
from src.apps.core.storage.files.domain.results.downloads import (
    FileDownload,
)


class FileDownloadPipeline:
    def __init__(
        self,
        execution: IFileDownloadExecution,
        local: ILocalFileStorage,
        s3: IS3FileStorage,
        read_stored: IStoredFileReader,
    ) -> None:
        """Bind preparation and the database-independent local/S3 adapters.

        Args:
            execution: Short native request returning materialized metadata.
            local: Existing APP adapter for recorded-path byte streams.
            s3: Existing APP adapter for scoped native S3 byte streams.
            read_stored: Restore and check the stored bytes as a stream.
        Returns:
            None. No request/session/stream is retained between calls.
        """
        self.execution = execution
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
            RuntimeError: An ambient application transaction is active.
            Exception: Metadata/configuration and local/S3 errors propagate;
                no records, current settings or physical bytes are modified.
        """
        if active_transaction() is not None:
            raise RuntimeError("Download cannot run inside a SQL transaction")
        prepared = await self.execution.prepare(id)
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
