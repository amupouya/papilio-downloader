from collections.abc import Awaitable, Callable
from typing import Protocol

from src.modules.storage.domain.collections import (
    ArchiveReceipt,
    ArtifactAttempt,
    CollectionMember,
    StoredMember,
)


class PlaylistFiles(Protocol):
    def stage(
        self, id: str, token: str, index: int, filename: str, size: int
    ) -> StoredMember: ...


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

    async def persist(self, token: str) -> ArchiveReceipt: ...


class ArtifactFiles(Protocol):
    def find_attempt(self, token: str) -> ArtifactAttempt | None: ...
    def stale(
        self, protected: tuple[str, ...], limit: int, age_seconds: int
    ) -> tuple[ArtifactAttempt, ...]: ...
    def sweep(
        self, protected: tuple[str, ...], preserve_media: bool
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
