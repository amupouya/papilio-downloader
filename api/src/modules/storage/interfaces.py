from typing import Protocol

from src.modules.storage.domain.collections import (
    CollectionMember,
    StoredMember,
)


class IArtifactCleanup(Protocol):
    async def remove(self, id: str, token: str) -> None: ...


class ArtifactFiles(Protocol):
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
