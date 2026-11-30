"""PostgreSQL contracts consumed by the application services."""

from collections.abc import Sequence
from typing import Protocol

from papilio.schemas.results import PagedType

from src.apps.core.storage.configs.domain.enums.backends import StorageBackend
from src.apps.core.storage.files.domain.models.db import (
    FileContentModel,
    FileModel,
)


class IFileContentRepository(Protocol):
    async def bulk_create(
        self, data: Sequence[FileContentModel]
    ) -> Sequence[FileContentModel]: ...

    async def create(self, data: FileContentModel) -> FileContentModel: ...

    async def exists_by_fingerprint(self, fingerprint: str) -> bool: ...

    async def exists_by_provider_id(self, provider_id: int) -> bool: ...

    async def exists_by_sha256(self, sha256: str) -> bool: ...

    async def find_by_fingerprint(
        self, fingerprint: str
    ) -> FileContentModel | None: ...

    async def find_by_sha256(self, sha256: str) -> FileContentModel | None: ...

    async def get_by_id(self, id: int) -> FileContentModel | None: ...

    async def get_by_ids(
        self, ids: Sequence[int]
    ) -> Sequence[FileContentModel]: ...

    async def get_by_sha256s(
        self, hashes: Sequence[str]
    ) -> Sequence[FileContentModel]: ...

    async def get_referenced_provider_ids(
        self, provider_ids: Sequence[int]
    ) -> Sequence[int]: ...

    async def list(
        self,
        *,
        limit: int,
        offset: int = 0,
        backend: StorageBackend | None = None,
        provider_id: int | None = None,
    ) -> PagedType[FileContentModel]: ...


class IFileRepository(Protocol):
    async def bulk_create(
        self, data: Sequence[FileModel]
    ) -> Sequence[FileModel]: ...

    async def create(self, data: FileModel) -> FileModel: ...

    async def exists_by_content_id(self, content_id: int) -> bool: ...

    async def exists_by_id(self, id: int) -> bool: ...

    async def get_by_id(self, id: int) -> FileModel | None: ...

    async def get_by_ids(self, ids: Sequence[int]) -> Sequence[FileModel]: ...

    async def get_referenced_content_ids(
        self, content_ids: Sequence[int]
    ) -> Sequence[int]: ...

    async def list(
        self,
        *,
        limit: int,
        offset: int = 0,
        content_id: int | None = None,
        original_name: str | None = None,
        mime_type: str | None = None,
    ) -> PagedType[FileModel]: ...
