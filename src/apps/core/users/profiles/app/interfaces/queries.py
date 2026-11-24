"""Reads of users who have started the bot."""

from collections.abc import Sequence
from typing import Protocol

from papilio.schemas.results import PagedType

from ...domain.dtos.records import (
    UserProfileBatch,
    UserProfilePage,
    UserProfileSearch,
)
from ...domain.models.records import UserProfileModel


class IUserProfiles(Protocol):
    async def get_by_id(self, profile_id: int) -> UserProfileModel: ...

    async def find_by_id(self, profile_id: int) -> UserProfileModel | None: ...

    async def find_by_telegram_id(
        self, telegram_user_id: int
    ) -> UserProfileModel | None: ...

    async def get_by_ids(
        self, data: UserProfileBatch
    ) -> Sequence[UserProfileModel]:
        """Return existing profiles once each, in unspecified order."""
        ...

    async def list(
        self, data: UserProfilePage
    ) -> PagedType[UserProfileModel]: ...

    async def search(
        self, data: UserProfileSearch
    ) -> PagedType[UserProfileModel]: ...
