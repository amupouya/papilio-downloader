"""PostgreSQL contracts consumed by the application services."""

from collections.abc import Sequence
from typing import Protocol

from src.apps.core.users.totals.domain.models.db import UserTotalModel


class IUserTotalRepository(Protocol):
    async def add_download(
        self, profile_id: int, *, count: int, size_bytes: int
    ) -> bool: ...

    async def find_by_profile_id(
        self, profile_id: int
    ) -> UserTotalModel | None: ...

    async def get_by_profile_ids(
        self, ids: Sequence[int]
    ) -> Sequence[UserTotalModel]: ...

    async def initialize(self, data: UserTotalModel) -> None: ...
