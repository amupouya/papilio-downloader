from contextlib import AbstractAsyncContextManager
from typing import Protocol

from anyio.abc import ByteReceiveStream

from src.apps.core.storage.files.app.interfaces.progress import (
    IFileTransferObserver,
)
from src.apps.core.storage.files.domain.results.content import PreparedContent
from src.apps.core.storage.providers.domain.dtos.configs import S3Config


class IPreparedMultipart(Protocol):
    @property
    def content(self) -> PreparedContent: ...

    async def complete(self) -> None: ...


class IS3Multipart(Protocol):
    def prepare(
        self,
        source: ByteReceiveStream,
        config: S3Config,
        *,
        max_bytes: int,
        observer: IFileTransferObserver,
    ) -> AbstractAsyncContextManager[IPreparedMultipart]: ...
