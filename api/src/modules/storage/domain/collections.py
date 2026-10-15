from dataclasses import dataclass


@dataclass(frozen=True)
class CollectionMember:
    archive_name: str
    filename: str
    bytes: int


@dataclass(frozen=True)
class StoredMember:
    index: int
    filename: str
    bytes: int


@dataclass(frozen=True)
class ArtifactAttempt:
    id: str
    token: str
    member_count: int


@dataclass(frozen=True)
class StoredObject:
    key: str
    sha256: str
    bytes: int


@dataclass(frozen=True)
class ArchiveReceipt:
    id: str
    token: str
    objects: tuple[StoredObject, ...]
