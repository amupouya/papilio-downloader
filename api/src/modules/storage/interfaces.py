from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import AbstractAsyncContextManager
from pathlib import Path
from typing import Protocol

from src.modules.storage.domain.collections import (
    ArchiveReceipt,
    ArtifactAttempt,
    CollectionMember,
    StoredMember,
)
from src.modules.storage.domain.retention import ArtifactDisposition


class PlaylistFiles(Protocol):
    def stage(
        self, id: str, token: str, index: int, filename: str, size: int
    ) -> StoredMember: ...


class IArtifactInspection(Protocol):
    async def verified_path(self, id: str, token: str, size: int) -> Path: ...


class IRecognitionInputs(Protocol):
    async def write(
        self, owner: int, id: str, chunks: AsyncIterator[bytes]
    ) -> str: ...
    async def get(self, owner: int, id: str) -> Path: ...
    async def remove(self, owner: int, id: str) -> None: ...
    async def sweep(self, protected: tuple[tuple[int, str], ...]) -> None: ...


class IPlaylistArtifacts(Protocol):
    async def stage(
        self, id: str, token: str, index: int, filename: str, size: int
    ) -> StoredMember: ...


class IArtifactCleanup(Protocol):
    async def sweep(
        self, protected: tuple[str, ...], *, preserve_media: bool = False
    ) -> int: ...

    async def stale(
        self, protected: tuple[str, ...], limit: int, age_seconds: int
    ) -> tuple[ArtifactAttempt, ...]: ...

    async def remove(self, id: str, token: str) -> None: ...


class IArtifactActivity(Protocol):
    def hold(
        self, id: str, token: str
    ) -> AbstractAsyncContextManager[None]: ...


class ArtifactObjects(Protocol):
    @property
    def enabled(self) -> bool: ...

    def persist(self, attempt: ArtifactAttempt) -> ArchiveReceipt: ...
    def verify(self, receipt: ArchiveReceipt) -> None: ...

    def restore(
        self,
        receipt: ArchiveReceipt,
        id: str,
        token: str,
        collection: bool,
        checkpoint: Callable[[int], bool],
    ) -> None: ...


class IArtifactRestore(Protocol):
    async def restore(
        self,
        source_token: str,
        id: str,
        token: str,
        sizes: tuple[int, ...],
        collection: bool,
        progress: Callable[[int], Awaitable[bool]],
    ) -> bool: ...


class ArchiveData(Protocol):
    async def get(self, token: str) -> ArchiveReceipt | None: ...
    async def add(self, receipt: ArchiveReceipt) -> None: ...


class IArtifactArchive(Protocol):
    @property
    def enabled(self) -> bool: ...

    async def persist(self, token: str) -> ArchiveReceipt | None: ...


class IArtifactRetention(Protocol):
    async def disposition(
        self, id: str | None, token: str
    ) -> ArtifactDisposition: ...


class ArtifactFiles(Protocol):
    def find_attempt(self, token: str) -> ArtifactAttempt | None: ...
    def stale(
        self, protected: tuple[str, ...], limit: int, age_seconds: int
    ) -> tuple[ArtifactAttempt, ...]: ...
    def sweep(
        self,
        protected: tuple[str, ...],
        preserve_media: bool,
        can_remove: Callable[[str, str], bool] | None = None,
    ) -> int: ...

    def remove(self, id: str, token: str) -> None: ...


class CollectionFiles(Protocol):
    def materialize(
        self,
        id: str,
        token: str,
        archive_bytes: int,
        members: tuple[CollectionMember, ...],
    ) -> tuple[StoredMember, ...]: ...


class ICollectionArtifacts(Protocol):
    async def materialize(
        self,
        id: str,
        token: str,
        archive_bytes: int,
        members: tuple[CollectionMember, ...],
    ) -> tuple[StoredMember, ...]: ...
