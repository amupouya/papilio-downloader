"""PostgreSQL contracts consumed by the application services."""

from typing import Protocol

from src.apps.core.storage.configs.domain.enums.backends import StorageBackend
from src.apps.core.storage.configs.domain.models.db import StorageConfigModel


class IStorageConfigRepository(Protocol):
    async def get_backend(self) -> StorageBackend | None: ...

    async def get_current(self) -> StorageConfigModel | None: ...

    async def save(self, backend: StorageBackend) -> StorageConfigModel: ...
