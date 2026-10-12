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
