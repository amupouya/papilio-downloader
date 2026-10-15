from typing import Protocol

from src.modules.storage.domain.collections import (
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
    async def sweep(self, protected: tuple[str, ...]) -> int: ...

    async def remove(self, id: str, token: str) -> None: ...


class ArtifactObjects(Protocol):
    def persist(self, id: str, token: str, member_count: int) -> None: ...


class IArtifactArchive(Protocol):
    async def persist(
        self, id: str, token: str, member_count: int
    ) -> None: ...


class ArtifactFiles(Protocol):
    def sweep(self, protected: tuple[str, ...]) -> int: ...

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
