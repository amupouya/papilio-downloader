"""PostgreSQL contracts consumed by the application services."""

from collections.abc import Mapping, Sequence
from typing import Protocol

from papilio.schemas.results import PagedType

from src.apps.core.access.scopes.domain.models.db import ScopeModel


class IScopeRepository(Protocol):
    async def create(self, data: ScopeModel) -> ScopeModel: ...

    async def find_by_key(self, key: str) -> ScopeModel | None: ...

    async def get_by_id(self, id: int) -> ScopeModel | None: ...

    async def get_by_ids(self, ids: Sequence[int]) -> Sequence[ScopeModel]: ...

    async def list(
        self,
        *,
        limit: int,
        offset: int = 0,
        title: str | None = None,
        is_active: bool | None = None,
    ) -> PagedType[ScopeModel]: ...

    async def remove_by_id(self, id: int) -> ScopeModel | None: ...

    async def update_by_id(
        self, id: int, changes: Mapping[str, object]
    ) -> ScopeModel | None: ...
