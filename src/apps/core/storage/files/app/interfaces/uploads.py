"""File ingestion and its short native SQL execution phases."""

from collections.abc import Awaitable, Callable
from contextlib import AbstractAsyncContextManager
from typing import Protocol

from anyio.abc import ByteReceiveStream

from src.apps.core.storage.files.domain.dtos.uploads import FileUpload
from src.apps.core.storage.files.domain.models.contents import FileContentModel
from src.apps.core.storage.files.domain.results.staging import StagedFile
from src.apps.core.storage.files.domain.results.uploads import (
    FileUploadDestination,
    FileUploadResult,
)


class IFileStager(Protocol):
    def stage(
        self, source: ByteReceiveStream, *, max_bytes: int
    ) -> AbstractAsyncContextManager[StagedFile]: ...

    def open(
        self, staged: StagedFile
    ) -> AbstractAsyncContextManager[ByteReceiveStream]: ...


class IFileUploadExecution(Protocol):
    async def prepare(self, fingerprint: str) -> FileUploadDestination | None:
        """Select a destination for content that is not registered yet."""
        ...

    async def complete(
        self,
        data: FileUpload,
        *,
        fingerprint: str,
        published: FileContentModel | None,
    ) -> FileUploadResult:
        """Register the reference and new physical metadata atomically."""
        ...


class IFileUpload(Protocol):
    async def upload(
        self,
        source: ByteReceiveStream,
        data: FileUpload,
        *,
        max_bytes: int,
        validator: Callable[[ByteReceiveStream], Awaitable[None]]
        | None = None,
    ) -> FileUploadResult:
        """Ingest a borrowed stream within its plaintext limit.

        The optional validator reads a plaintext stream in memory before
        publication. It must finish inside its call and leaves storage
        unchanged on rejection.
        """
        ...
