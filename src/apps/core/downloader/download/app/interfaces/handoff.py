from typing import Protocol

from anyio.abc import ByteReceiveStream

from src.apps.core.storage.files.domain.dtos.uploads import FileUpload


class IFileHandoff(Protocol):
    async def send(
        self,
        download_id: int,
        position: int,
        source: ByteReceiveStream,
        data: FileUpload,
        *,
        total_bytes: int | None,
    ) -> int: ...
