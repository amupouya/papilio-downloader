"""Stage and hash the masked bytes before local or S3 publication."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

from anyio import EndOfStream, TemporaryDirectory, open_file, to_thread
from anyio.abc import ByteReceiveStream
from anyio.streams.file import FileReadStream

from src.apps.core.storage.files.app.interfaces.progress import (
    IFileTransferObserver,
)
from src.apps.core.storage.files.domain.results.staging import StagedFile
from src.apps.core.storage.files.infra.content.masking import FileMask
from src.apps.core.storage.files.infra.content.reader import (
    CHUNK_SIZE,
    XORFileReader,
)


class FileStager:
    def __init__(self, *, directory: Path | None = None) -> None:
        self.directory = directory

    @asynccontextmanager
    async def stage(
        self,
        source: ByteReceiveStream,
        *,
        max_bytes: int,
        observer: IFileTransferObserver | None = None,
    ) -> AsyncGenerator[StagedFile]:
        """Stage a bounded source and yield the masked file until context exit.

        Args:
            source: Caller-owned file stream.
            max_bytes: Maximum accepted input bytes.
            observer: Optional counters for the local encrypted write.

        Yields:
            The staged path, nonce and completed hashes.

        Raises:
            ValueError: A negative limit or an input that exceeds the limit.
            OSError: The temporary file cannot be written completely.
        """
        mask = FileMask(max_bytes)
        parent = str(self.directory) if self.directory is not None else None
        async with TemporaryDirectory(prefix="upload-", dir=parent) as folder:
            path = Path(folder) / "content"
            staged = await self._write(source, mask, path, observer)
            yield staged

    @asynccontextmanager
    async def open(
        self, staged: StagedFile
    ) -> AsyncGenerator[ByteReceiveStream]:
        """Open staged content for read-only validation before publication."""
        async with (
            await FileReadStream.from_path(staged.path) as source,
            XORFileReader(
                source,
                nonce=staged.nonce,
                size_bytes=staged.size_bytes,
                expected_sha256=staged.sha256,
            ) as restored,
        ):
            yield restored

    async def _write(
        self,
        source: ByteReceiveStream,
        mask: FileMask,
        path: Path,
        observer: IFileTransferObserver | None,
    ) -> StagedFile:
        async with await open_file(path, "xb") as target:

            def write_chunk(chunk: bytes) -> None:
                if target.wrapped.write(mask.update(chunk)) != len(chunk):
                    raise OSError("Incomplete staged file write")

            while True:
                try:
                    chunk = await source.receive(mask.read_limit(CHUNK_SIZE))
                except EndOfStream:
                    break
                if observer is not None:
                    await observer.received(len(chunk))
                await to_thread.run_sync(write_chunk, chunk)
                if observer is not None:
                    await observer.uploaded(len(chunk))

        if observer is not None:
            await observer.source_finished()
        content = mask.content()
        return StagedFile(
            path=path,
            storage_key=content.storage_key,
            sha256=content.sha256,
            size_bytes=content.size_bytes,
            fingerprint=content.fingerprint,
            nonce=content.nonce,
        )
