"""Focused profile lookups and set reads."""

from collections.abc import Sequence

from papilio.schemas.results import PagedType
from papilio.tools.checks import IDChecks

from src.apps.core.users.profiles.app.interfaces.repositories import (
    IUserProfileRepository,
)
from src.apps.core.users.profiles.domain.dtos.reads import (
    UserProfileBatch,
    UserProfilePage,
    UserProfileSearch,
)
from src.apps.core.users.profiles.domain.models.db import UserProfileModel


class UserProfileReaderService(IDChecks[UserProfileModel]):
    entity = "BotUserProfile"

    def __init__(self, repo: IUserProfileRepository) -> None:
        self.repo = repo

    async def find_by_id(self, profile_id: int) -> UserProfileModel | None:
        """Return the registered profile for its internal identity."""
        profile = await self.repo.get_by_id(profile_id)
        return profile

    async def get_by_id(self, profile_id: int) -> UserProfileModel:
        """Require a registered profile for its internal identity."""
        profile = await self.find_by_id(profile_id)
        return self._check_for_id_existence(profile_id, profile)

    async def find_by_telegram_id(
        self, telegram_user_id: int
    ) -> UserProfileModel | None:
        """Return the observed profile for this Telegram user, if present."""
        profile = await self.repo.find_by_telegram_id(telegram_user_id)
        return profile

    async def get_by_ids(
        self, data: UserProfileBatch
    ) -> Sequence[UserProfileModel]:
        """Read all existing profiles in the bounded identity set."""
        profiles = await self.repo.get_by_ids(data.ids)
        return profiles

    async def list(self, data: UserProfilePage) -> PagedType[UserProfileModel]:
        """Page all registered profiles in ascending identity order."""
        page = await self.repo.get_paged(
            limit=data.per_page, offset=(data.page - 1) * data.per_page
        )
        return page

    async def search(
        self, data: UserProfileSearch
    ) -> PagedType[UserProfileModel]:
        """Return a page of matching profiles and its total count."""
        page = await self.repo.search(
            q=" ".join((data.q or "").split()),
            telegram_user_id=data.telegram_user_id,
            limit=data.per_page,
            offset=(data.page - 1) * data.per_page,
        )
        return page
