from papilio.infra.db.repositories.backends.postgresql import (
    PGPersistenceRepository,
)
from papilio.infra.db.tools.read import fetch_page
from papilio.schemas.results import PagedType
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlmodel import col

from src.apps.telegram.audience.memberships.domain.models.records import (
    TelegramMembershipEventModel,
)
from src.apps.telegram.audience.memberships.infra.pg.tables import (
    TelegramMembershipEventTable,
)


class MembershipEventRepository(
    PGPersistenceRepository[TelegramMembershipEventModel]
):
    table = TelegramMembershipEventTable

    async def add(self, event: TelegramMembershipEventModel) -> None:
        """Persist a transition once, including late events."""
        stmt = (
            insert(self.table)
            .values(event.to_row())
            .on_conflict_do_nothing(constraint="uq_telegram_membership_event")
        )
        await self.uow.execute(stmt)

    async def page(
        self,
        promotion_id: int,
        *,
        telegram_user_id: int | None,
        limit: int,
        offset: int,
    ) -> PagedType[TelegramMembershipEventModel]:
        """Page newest transitions for the channel, optionally for one user."""
        stmt = select(self.table).where(
            col(self.table.promotion_id) == promotion_id
        )
        if telegram_user_id is not None:
            stmt = stmt.where(
                col(self.table.telegram_user_id) == telegram_user_id
            )
        stmt = stmt.order_by(
            col(self.table.observed_at).desc(),
            col(self.table.update_id).desc(),
        )
        result = await fetch_page(self.uow, stmt, limit=limit, offset=offset)
        return result
