from hashlib import sha256
from secrets import token_bytes
from uuid import uuid4

from anyio import EndOfStream, to_thread
from anyio.abc import ByteReceiveStream

from src.apps.core.storage.files.app.interfaces.progress import (
    IFileTransferObserver,
)
from src.apps.core.storage.files.domain.results.content import PreparedContent
from src.apps.core.storage.files.infra.content.reader import CHUNK_SIZE
from src.apps.core.storage.files.infra.native.xor import NONCE_BYTES, xor_chunk


class FileMask:
    def __init__(self, max_bytes: int) -> None:
        if max_bytes < 0:
            raise ValueError("max_bytes must be nonnegative")
        self.max_bytes = max_bytes
        self.size_bytes = 0
        self.nonce = token_bytes(NONCE_BYTES)
        self.stored_hash = sha256()
        self.fingerprint = sha256()
        identity = uuid4().hex
        self.key = f"{identity[:2]}/{identity}"

    def read_limit(self, max_bytes: int) -> int:
        """Allow one excess byte to detect an oversized file.

        Args:
            max_bytes: Maximum bytes requested by the stream consumer.
        Returns:
            Bound for the next read, including the final sentinel byte.
        """
        return min(max_bytes, CHUNK_SIZE, self.max_bytes - self.size_bytes + 1)

    def update(self, chunk: bytes) -> bytes:
        """Mask a block and accumulate hashes for both forms.

        Args:
            chunk: The next contiguous block of original bytes.
        Returns:
            Masked bytes of the same length at the corresponding offset.
        Raises:
            ValueError: The original input exceeds its byte limit.
        """
        if self.size_bytes + len(chunk) > self.max_bytes:
            raise ValueError("File exceeds max_bytes")
        masked = xor_chunk(chunk, self.nonce, self.size_bytes)
        self.stored_hash.update(masked)
        self.fingerprint.update(chunk)
        self.size_bytes += len(chunk)
        return masked

    def content(self) -> PreparedContent:
        """Materialize key, nonce, hashes and size for the consumed bytes.

        Returns:
            Metadata for the consumed prefix, finalized by the caller at EOF.
        """
        return PreparedContent(
            storage_key=self.key,
            sha256=self.stored_hash.hexdigest(),
            nonce=self.nonce.hex(),
            size_bytes=self.size_bytes,
            fingerprint=self.fingerprint.hexdigest(),
        )


class MaskedFileStream(ByteReceiveStream):
    def __init__(
        self,
        source: ByteReceiveStream,
        mask: FileMask,
        observer: IFileTransferObserver,
    ) -> None:
        self.source = source
        self.mask = mask
        self.observer = observer

    async def receive(self, max_bytes: int = CHUNK_SIZE) -> bytes:
        """Read and mask the next bounded block of original bytes.

        Args:
            max_bytes: Maximum result size in bytes.
        Returns:
            The next masked block within the source's byte limit.
        Raises:
            EndOfStream: The borrowed original reached EOF.
            ValueError: The original input exceeds its byte limit.
        """
        try:
            chunk = await self.source.receive(self.mask.read_limit(max_bytes))
        except EndOfStream:
            await self.observer.source_finished()
            raise
        masked = await to_thread.run_sync(self.mask.update, chunk)
        await self.observer.received(len(chunk))
        return masked

    async def aclose(self) -> None:
        """Leave closing the original byte stream to its owning context.

        Returns:
            None. The caller closes the borrowed source.
        """
