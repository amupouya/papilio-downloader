"""Maintain and read the registered profile's lifetime counters."""

from collections.abc import Sequence

from papilio.core import resources
from papilio.errors.exceptions import NotFoundException
from papilio.infra.db.tools.decorators import transactional
from papilio.tools.checks import Checks

from src.apps.core.users.totals.app.interfaces.repositories import (
    IUserTotalRepository,
)
from src.apps.core.users.totals.domain.dtos.batch import UserTotalsBatch
from src.apps.core.users.totals.domain.models.db import UserTotalModel


class UserTotalService(Checks[UserTotalModel]):
    entity = "UserTotal"

    def __init__(self, repo: IUserTotalRepository) -> None:
        self.repo = repo

    @transactional
    async def initialize(self, profile_id: int) -> None:
        """Create a zeroed total once for a registered profile."""
        await self.repo.initialize(
            UserTotalModel(
                profile_id=profile_id, download_count=0, download_bytes=0
            )
        )

    @transactional
    async def add_download(
        self, profile_id: int, *, count: int, size_bytes: int
    ) -> None:
        """Add the confirmed item count and its total bytes together."""
        if not await self.repo.add_download(
            profile_id, count=count, size_bytes=size_bytes
        ):
            raise NotFoundException(
                message="Bot profile totals are missing",
                message_code=resources.NOT_FOUND_ERROR,
                entity="UserTotal",
                identifier="profile_id",
                identifier_value=profile_id,
            )

    async def find_by_profile_id(
        self, profile_id: int
    ) -> UserTotalModel | None:
        """Return totals for the profile, or None when it is missing."""
        total = await self.repo.find_by_profile_id(profile_id)
        return total

    async def get_by_profile_id(self, profile_id: int) -> UserTotalModel:
        """Require a stored totals row for this profile."""
        total = await self.find_by_profile_id(profile_id)
        return self._check_for_existence("profile_id", profile_id, total)

    async def get_by_profile_ids(
        self, data: UserTotalsBatch
    ) -> Sequence[UserTotalModel]:
        """Read totals for the bounded set of registered profile identities."""
        totals = await self.repo.get_by_profile_ids(data.profile_ids)
        return totals
