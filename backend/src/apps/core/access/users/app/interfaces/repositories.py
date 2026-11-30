"""PostgreSQL contracts consumed by the application services."""

from collections.abc import Mapping, Sequence
from typing import Protocol

from papilio.schemas.results import PagedType

from src.apps.core.access.users.domain.models.access import UserAccess
from src.apps.core.access.users.domain.models.db import UserModel


class IUserRepository(Protocol):
    async def create(self, data: UserModel) -> UserModel: ...

    async def exists_by_role_id(self, role_id: int) -> bool: ...

    async def find_access(self, id: int) -> UserAccess | None: ...

    async def find_by_mobile(self, mobile: str) -> UserModel | None: ...

    async def get_by_id(self, id: int) -> UserModel | None: ...

    async def get_by_ids(self, ids: Sequence[int]) -> Sequence[UserModel]: ...

    async def list(
        self,
        *,
        limit: int,
        offset: int = 0,
        q: str | None = None,
        role_id: int | None = None,
        is_active: bool | None = None,
    ) -> PagedType[UserModel]: ...

    async def remove_by_id(self, id: int) -> UserModel | None: ...

    async def replace_password_hash(
        self, id: int, current: str, replacement: str
    ) -> UserModel | None: ...

    async def update_by_id(
        self, id: int, changes: Mapping[str, object]
    ) -> UserModel | None: ...
