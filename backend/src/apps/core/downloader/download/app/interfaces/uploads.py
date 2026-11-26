from typing import Protocol

from anyio.abc import ByteReceiveStream

from src.apps.core.downloader.download.domain.dtos.transfers import (
    UploadTransfer,
)


class IReceivedUpload(Protocol):
    async def store(
        self, transfer: UploadTransfer, source: ByteReceiveStream
    ) -> int: ...
