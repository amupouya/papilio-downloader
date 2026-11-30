"""PostgreSQL contracts consumed by the application services."""

from collections.abc import Mapping, Sequence
from typing import Protocol

from papilio.schemas.results import PagedType

from src.apps.core.access.roles.domain.dtos.role_scopes import RoleScopeUpdate
from src.apps.core.access.roles.domain.models.db import (
    RoleModel,
    RoleScopeModel,
)
from src.apps.core.access.roles.domain.models.details import (
    RoleAccess,
    RoleDetailsResult,
)


class IRoleRepository(Protocol):
    async def create(self, data: RoleModel) -> RoleModel: ...

    async def find_by_key(self, key: str) -> RoleModel | None: ...

    async def get_by_id(self, id: int) -> RoleModel | None: ...

    async def get_by_ids(self, ids: Sequence[int]) -> Sequence[RoleModel]: ...

    async def list(
        self,
        *,
        limit: int,
        offset: int = 0,
        title: str | None = None,
        is_active: bool | None = None,
    ) -> PagedType[RoleModel]: ...

    async def remove_by_id(self, id: int) -> RoleModel | None: ...

    async def update_by_id(
        self, id: int, changes: Mapping[str, object]
    ) -> RoleModel | None: ...


class IRoleReader(Protocol):
    async def find_access(self, id: int) -> RoleAccess | None: ...

    async def get_by_id(self, id: int) -> RoleDetailsResult | None: ...

    async def get_by_ids(
        self, ids: Sequence[int]
    ) -> list[RoleDetailsResult]: ...

    async def list(
        self,
        *,
        limit: int,
        offset: int = 0,
        title: str | None = None,
        is_active: bool | None = None,
    ) -> PagedType[RoleDetailsResult]: ...


class IRoleScopeRepository(Protocol):
    async def bulk_create(
        self, data: Sequence[RoleScopeModel]
    ) -> Sequence[RoleScopeModel]: ...

    async def bulk_update_permissions(
        self, role_id: int, data: Sequence[RoleScopeUpdate]
    ) -> Sequence[RoleScopeModel]: ...

    async def create(self, data: RoleScopeModel) -> RoleScopeModel: ...

    async def find_by_role_and_scope(
        self, role_id: int, scope_id: int
    ) -> RoleScopeModel | None: ...

    async def get_by_scope_ids(
        self, role_id: int, scope_ids: Sequence[int]
    ) -> Sequence[RoleScopeModel]: ...

    async def list(
        self,
        *,
        limit: int,
        offset: int = 0,
        role_id: int | None = None,
        scope_id: int | None = None,
    ) -> PagedType[RoleScopeModel]: ...

    async def remove_for_role(
        self, role_id: int, scope_id: int
    ) -> RoleScopeModel | None: ...

    async def update_permissions(
        self, role_id: int, scope_id: int, permissions: int
    ) -> RoleScopeModel | None: ...
