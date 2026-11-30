"""Per-profile totals operations owned by the users group."""

from collections.abc import Sequence
from typing import Protocol

from src.apps.core.users.totals.domain.dtos.batch import UserTotalsBatch
from src.apps.core.users.totals.domain.models.db import UserTotalModel


class IUserTotals(Protocol):
    async def initialize(self, profile_id: int) -> None:
        """Initialize registered-user totals in the start transaction."""
        ...

    async def add_download(
        self, profile_id: int, *, count: int, size_bytes: int
    ) -> None:
        """Apply one new receipt in the confirmed-download transaction."""
        ...

    async def find_by_profile_id(
        self, profile_id: int
    ) -> UserTotalModel | None: ...

    async def get_by_profile_id(self, profile_id: int) -> UserTotalModel: ...

    async def get_by_profile_ids(
        self, data: UserTotalsBatch
    ) -> Sequence[UserTotalModel]:
        """Return existing totals once per profile, in unspecified order."""
        ...
