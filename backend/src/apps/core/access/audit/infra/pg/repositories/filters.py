"""Read filter options for the audit collection."""

from papilio.infra.db.repositories.backends.postgresql import PGReader
from sqlalchemy import func, select
from sqlmodel import col

from src.apps.core.access.audit.domain.enums.actions import AuditAction
from src.apps.core.access.audit.domain.models.filters import AuditOptions
from src.apps.core.access.audit.infra.pg.tables import AuditTable


class AuditFilterReader(PGReader):
    async def get_options(
        self, *, actor_id: int | None = None
    ) -> AuditOptions:
        """Read action counts and time bounds for one audit collection.

        Args:
            actor_id: Historical actor identity or None for the global list.

        Returns:
            Observed action counts and nullable UTC history bounds.
        """
        conditions = (
            [col(AuditTable.actor_id) == actor_id]
            if actor_id is not None
            else []
        )

        action = col(AuditTable.action)
        stmt = (
            select(action, func.count())
            .where(*conditions)
            .group_by(action)
            .order_by(action)
        )
        actions = await self.uow.execute(stmt)

        time = col(AuditTable.created_at)
        stmt = select(func.min(time), func.max(time)).where(*conditions)
        bounds = await self.uow.execute(stmt)
        first, last = bounds.tuples().one()
        return AuditOptions(
            actions={
                AuditAction(key): count for key, count in actions.tuples()
            },
            first=first,
            last=last,
        )
