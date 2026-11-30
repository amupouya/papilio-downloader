"""Reads of Telegram users observed by the bot."""

from collections.abc import Sequence
from typing import Protocol

from papilio.schemas.results import PagedType

from src.apps.core.users.profiles.domain.dtos.reads import (
    UserProfileBatch,
    UserProfilePage,
    UserProfileSearch,
)
from src.apps.core.users.profiles.domain.models.db import UserProfileModel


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
