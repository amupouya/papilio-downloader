"""Stage and hash the masked bytes before local or S3 publication."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from hashlib import sha256
from pathlib import Path
from secrets import token_bytes
from uuid import uuid4

from anyio import EndOfStream, TemporaryDirectory, open_file, to_thread
from anyio.abc import ByteReceiveStream
from anyio.streams.file import FileReadStream

from src.apps.core.storage.files.domain.results.staging import StagedFile
from src.apps.core.storage.files.infra.content.reader import (
    CHUNK_SIZE,
    XORFileReader,
)
from src.apps.core.storage.files.infra.native.xor import NONCE_BYTES, xor_chunk


class FileStager:
    def __init__(self, *, directory: Path | None = None) -> None:
        self.directory = directory

    @asynccontextmanager
    async def stage(
        self, source: ByteReceiveStream, *, max_bytes: int
    ) -> AsyncGenerator[StagedFile]:
        """Stage a bounded source and yield the masked file until context exit.

        Args:
            source: Caller-owned file stream.
            max_bytes: Maximum accepted input bytes.

        Yields:
            The staged path, nonce and completed hashes.

        Raises:
            ValueError: A negative limit or an input that exceeds the limit.
            OSError: The temporary file cannot be written completely.
        """
        if max_bytes < 0:
            raise ValueError("max_bytes must be nonnegative")
        parent = str(self.directory) if self.directory is not None else None
        async with TemporaryDirectory(prefix="upload-", dir=parent) as folder:
            path = Path(folder) / "content"
            staged = await self._write(source, path, max_bytes)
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
        self, source: ByteReceiveStream, path: Path, max_bytes: int
    ) -> StagedFile:
        nonce = token_bytes(NONCE_BYTES)
        stored_hash = sha256()
        fingerprint = sha256()
        size_bytes = 0

        async with await open_file(path, "xb") as target:

            def write_chunk(chunk: bytes, offset: int) -> None:
                masked = xor_chunk(chunk, nonce, offset)
                if target.wrapped.write(masked) != len(masked):
                    raise OSError("Incomplete staged file write")
                stored_hash.update(masked)
                fingerprint.update(chunk)

            while True:
                try:
                    chunk = await source.receive(
                        min(CHUNK_SIZE, max_bytes - size_bytes + 1)
                    )
                except EndOfStream:
                    break
                if size_bytes + len(chunk) > max_bytes:
                    raise ValueError("File exceeds max_bytes")
                await to_thread.run_sync(write_chunk, chunk, size_bytes)
                size_bytes += len(chunk)

        object_id = uuid4().hex
        return StagedFile(
            path=path,
            storage_key=f"{object_id[:2]}/{object_id}",
            sha256=stored_hash.hexdigest(),
            size_bytes=size_bytes,
            fingerprint=fingerprint.hexdigest(),
            nonce=nonce.hex(),
        )
