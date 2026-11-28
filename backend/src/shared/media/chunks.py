from anyio import ClosedResourceError, EndOfStream
from anyio.abc import ObjectReceiveStream

from src.shared.media.errors import MediaSourceError
from src.shared.media.results import MediaBody


class CheckedMediaChunks(ObjectReceiveStream[bytes]):
    def __init__(self, body: MediaBody) -> None:
        self.body = body
        self.size_bytes = 0
        self.closed = False

    async def receive(self) -> bytes:
        """Read one source chunk on demand.

        Returns:
            The next nonempty original byte chunk.
        Raises:
            EndOfStream: A nonempty, complete source reached EOF.
            ClosedResourceError: This adapter has been closed.
            MediaSourceError: The body is empty or disagrees with its size.
        """
        if self.closed:
            raise ClosedResourceError
        expected = self.body.size_bytes
        async for chunk in self.body.chunks:
            if not chunk:
                continue
            self.size_bytes += len(chunk)
            if expected is not None and self.size_bytes > expected:
                raise MediaSourceError("incomplete_media")
            return chunk
        if expected is not None and self.size_bytes != expected:
            raise MediaSourceError("incomplete_media")
        if not self.size_bytes:
            raise MediaSourceError("empty_media")
        raise EndOfStream

    async def aclose(self) -> None:
        """Close the adapter; the media context owns the source iterator."""
        self.closed = True
