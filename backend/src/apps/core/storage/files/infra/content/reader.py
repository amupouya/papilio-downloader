"""Restore a stored byte stream and verify its size and SHA-256."""

from hashlib import sha256
from hmac import compare_digest

from anyio import BrokenResourceError, ClosedResourceError, EndOfStream
from anyio.abc import ByteReceiveStream

from src.apps.core.storage.files.infra.native.xor import NONCE_BYTES, xor_chunk

CHUNK_SIZE = 1024 * 1024


class XORFileReader(ByteReceiveStream):
    """Restore one borrowed stream and check the stored-byte hash at EOF."""

    def __init__(
        self,
        source: ByteReceiveStream,
        *,
        nonce: str,
        size_bytes: int,
        expected_sha256: str,
    ) -> None:
        self.source = source
        self.nonce = bytes.fromhex(nonce)
        if len(self.nonce) != NONCE_BYTES:
            raise ValueError("Invalid file nonce")
        self.size_bytes = size_bytes
        self.expected_sha256 = expected_sha256
        self.digest = sha256()
        self.offset = 0
        self.finished = False
        self.closed = False

    async def receive(self, max_bytes: int = 65536) -> bytes:
        """Read a bounded block and check size and digest before EOF."""
        if max_bytes < 1:
            raise ValueError("max_bytes must be positive")
        if self.closed:
            raise ClosedResourceError
        if self.finished:
            raise EndOfStream
        if self.offset == self.size_bytes:
            await self._finish()
            raise EndOfStream

        limit = min(max_bytes, CHUNK_SIZE, self.size_bytes - self.offset)
        try:
            stored = await self.source.receive(limit)
        except EndOfStream as error:
            raise BrokenResourceError("Stored file is truncated") from error

        offset = self.offset
        self.offset += len(stored)
        self.digest.update(stored)
        if self.offset == self.size_bytes:
            await self._finish()
        return xor_chunk(stored, self.nonce, offset)

    async def _finish(self) -> None:
        try:
            await self.source.receive(1)
        except EndOfStream:
            pass
        else:
            raise BrokenResourceError("Stored file has excess bytes")
        if not compare_digest(self.digest.hexdigest(), self.expected_sha256):
            raise BrokenResourceError("Stored file hash does not match")
        self.finished = True

    async def aclose(self) -> None:
        """Close this reader. Its caller owns the underlying stream."""
        self.closed = True
