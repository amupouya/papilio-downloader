"""Unique receipt recording and authoritative reporting in PostgreSQL."""

from collections.abc import Sequence

from papilio.infra.db.repositories.backends.postgresql import (
    PGIdentifiedRepository,
)
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlmodel import col

from src.apps.core.users.stats.domain.models.channels import ChannelStats
from src.apps.core.users.stats.domain.models.db import UserStatModel
from src.shared.enums.channels import DownloadChannel

from ..tables import UserStatTable


class UserStatRepository(PGIdentifiedRepository[UserStatModel]):
    table = UserStatTable

    async def insert_if_absent(self, data: UserStatModel) -> bool:
        """Record the receipt once, leaving any existing evidence untouched."""
        stmt = (
            insert(self.table)
            .values(data.to_row())
            .on_conflict_do_nothing(index_elements=[col(self.table.id)])
            .returning(col(self.table.id))
        )
        result = await self.uow.execute(stmt)
        return result.scalar_one_or_none() is not None

    async def by_channel(
        self, *, profile_id: int | None, channel: DownloadChannel | None
    ) -> Sequence[ChannelStats]:
        """Aggregate confirmed downloads by channel in stable channel order.

        Args:
            profile_id: Scope to one registered profile, or all when absent.
            channel: Exact channel filter, or all when absent.

        Returns:
            Only channels with observed downloads. Sizes are exact bytes.
        """
        source = col(self.table.channel)
        stmt = (
            select(
                source,
                func.sum(col(self.table.count)),
                func.sum(col(self.table.size_bytes)),
            )
            .group_by(source)
            .order_by(source)
        )
        if profile_id is not None:
            stmt = stmt.where(col(self.table.profile_id) == profile_id)
        if channel is not None:
            stmt = stmt.where(source == channel)
        result = await self.uow.execute(stmt)
        return [
            ChannelStats(
                channel=key,
                download_count=int(count),
                download_bytes=int(size_bytes),
            )
            for key, count, size_bytes in result.tuples()
        ]
