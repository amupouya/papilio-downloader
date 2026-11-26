from anyio import ClosedResourceError, EndOfStream
from anyio.abc import ByteReceiveStream
from nats.aio.client import Client

from src.apps.core.downloader.download.infra.broker.config import BrokerConfig


class RemoteFileStream(ByteReceiveStream):
    def __init__(self, client: Client, inbox: str) -> None:
        self.client = client
        self.inbox = inbox
        self.owner = client.new_inbox()
        self.closed = False

    async def receive(
        self, max_bytes: int = BrokerConfig.chunk_bytes
    ) -> bytes:
        """Pull at most one bounded block from the originating worker.

        Args:
            max_bytes: Maximum bytes the caller can accept.
        Returns:
            The next nonempty source block.
        Raises:
            EndOfStream: The origin confirmed a valid EOF.
            OSError: The origin rejected the source or returned a bad block.
            ClosedResourceError: The receive stream is closed.
        """
        if self.closed:
            raise ClosedResourceError
        limit = min(
            max_bytes, BrokerConfig.chunk_bytes, self.client.max_payload
        )
        if limit < 1:
            raise ValueError("max_bytes must be positive")
        response = await self.client.request(
            f"{self.inbox}.chunk",
            timeout=BrokerConfig.wait_seconds,
            headers={
                BrokerConfig.owner_header: self.owner,
                BrokerConfig.size_header: str(limit),
            },
        )
        state = (response.headers or {}).get(BrokerConfig.status_header)
        if state == "end":
            raise EndOfStream
        if state == "failed":
            raise OSError("Download source stream stopped")
        if not 0 < len(response.data) <= limit:
            raise OSError("Invalid download stream block")
        return response.data

    async def aclose(self) -> None:
        """Close this reader and leave the source to its owner.

        Returns:
            None. The download worker releases the original source.
        """
        self.closed = True
