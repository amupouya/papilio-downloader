"""Atomic initialization and increments of the per-user totals."""

from collections.abc import Sequence

from papilio.infra.db.repositories.backends.postgresql import PGRepository
from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlmodel import col

from src.apps.core.users.totals.domain.models.db import UserTotalModel

from ..tables import UserTotalTable


class UserTotalRepository(PGRepository[UserTotalModel]):
    table = UserTotalTable

    async def initialize(self, data: UserTotalModel) -> None:
        """Create totals for a profile while preserving any existing counts."""
        stmt = (
            insert(self.table)
            .values(data.to_row())
            .on_conflict_do_nothing(
                index_elements=[col(self.table.profile_id)]
            )
        )
        await self.uow.execute(stmt)

    async def add_download(
        self, profile_id: int, *, count: int, size_bytes: int
    ) -> bool:
        """Increment both totals in SQL for an existing profile."""
        stmt = (
            update(self.table)
            .where(col(self.table.profile_id) == profile_id)
            .values(
                download_count=col(self.table.download_count) + count,
                download_bytes=col(self.table.download_bytes) + size_bytes,
            )
            .returning(col(self.table.profile_id))
        )
        result = await self.uow.execute(stmt)
        return result.scalar_one_or_none() is not None

    async def find_by_profile_id(
        self, profile_id: int
    ) -> UserTotalModel | None:
        """Return the materialized totals for the exact profile ID."""
        totals = await self.get_one(col(self.table.profile_id) == profile_id)
        return totals

    async def get_by_profile_ids(
        self, ids: Sequence[int]
    ) -> Sequence[UserTotalModel]:
        """Read a bounded set of totals through one native selection."""
        stmt = select(self.table).where(col(self.table.profile_id).in_(ids))
        result = await self.uow.execute(stmt)
        return result.scalars().all()
