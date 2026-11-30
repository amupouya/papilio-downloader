"""PostgreSQL contracts consumed by the application services."""

from collections.abc import Mapping, Sequence
from typing import Protocol

from papilio.schemas.results import PagedType
from pydantic import JsonValue

from src.apps.core.storage.providers.domain.models.connection import (
    StorageProviderConfigSnapshot,
)
from src.apps.core.storage.providers.domain.models.db import (
    StorageProviderConfigModel,
    StorageProviderModel,
)


class IStorageProviderConfigRepository(Protocol):
    async def create(
        self, data: StorageProviderConfigModel
    ) -> StorageProviderConfigModel: ...

    async def find_active(self) -> StorageProviderConfigSnapshot | None: ...

    async def get_by_provider_id(
        self, provider_id: int
    ) -> StorageProviderConfigModel | None: ...

    async def get_by_provider_ids(
        self, provider_ids: Sequence[int]
    ) -> Sequence[StorageProviderConfigModel]: ...

    async def update_by_provider_id(
        self, provider_id: int, config: dict[str, JsonValue]
    ) -> StorageProviderConfigModel | None: ...


class IStorageProviderRepository(Protocol):
    async def create(
        self, data: StorageProviderModel
    ) -> StorageProviderModel: ...

    async def find_active(self) -> StorageProviderModel | None: ...

    async def find_active_id(self) -> int | None: ...

    async def find_by_key(self, key: str) -> StorageProviderModel | None: ...

    async def get_by_id(self, id: int) -> StorageProviderModel | None: ...

    async def get_by_ids(
        self, ids: Sequence[int]
    ) -> Sequence[StorageProviderModel]: ...

    async def get_by_keys(
        self, keys: Sequence[str]
    ) -> Sequence[StorageProviderModel]: ...

    async def list(
        self,
        *,
        limit: int,
        offset: int = 0,
        title: str | None = None,
        is_active: bool | None = None,
    ) -> PagedType[StorageProviderModel]: ...

    async def remove_by_id(self, id: int) -> StorageProviderModel | None: ...

    async def update_by_id(
        self, id: int, changes: Mapping[str, object]
    ) -> StorageProviderModel | None: ...
