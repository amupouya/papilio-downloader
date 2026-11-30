"""PostgreSQL contracts consumed by the application services."""

from collections.abc import Sequence
from typing import Protocol

from papilio.schemas.results import PagedType

from src.apps.core.users.profiles.domain.models.db import UserProfileModel


class IUserProfileRepository(Protocol):
    async def find_by_telegram_id(
        self, telegram_user_id: int
    ) -> UserProfileModel | None: ...

    async def get_by_id(self, id: int) -> UserProfileModel | None: ...

    async def get_by_ids(
        self, ids: Sequence[int]
    ) -> Sequence[UserProfileModel]: ...

    async def get_paged(
        self, limit: int, offset: int = 0
    ) -> PagedType[UserProfileModel]: ...

    async def save_observation(
        self, data: UserProfileModel
    ) -> UserProfileModel: ...

    async def search(
        self, *, q: str, telegram_user_id: int | None, limit: int, offset: int
    ) -> PagedType[UserProfileModel]: ...
