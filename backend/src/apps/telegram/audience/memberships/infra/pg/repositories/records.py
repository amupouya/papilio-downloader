from collections.abc import Sequence

from papilio.infra.db.repositories.backends.postgresql import (
    PGPersistenceRepository,
)
from sqlalchemy import and_, func, or_, select
from sqlalchemy.dialects.postgresql import Insert, insert
from sqlmodel import col

from src.apps.telegram.audience.memberships.domain.models.records import (
    TelegramMembershipModel,
)
from src.apps.telegram.audience.memberships.infra.pg.tables import (
    TelegramMembershipTable,
)


class MembershipRepository(PGPersistenceRepository[TelegramMembershipModel]):
    table = TelegramMembershipTable

    async def find(
        self, promotion_id: int, telegram_user_id: int
    ) -> TelegramMembershipModel | None:
        """Read a user's last observation under one promotion."""
        result = await self.get_one(
            col(self.table.promotion_id) == promotion_id,
            col(self.table.telegram_user_id) == telegram_user_id,
        )
        return result

    async def find_by_promotions(
        self, promotion_ids: Sequence[int], telegram_user_id: int
    ) -> Sequence[TelegramMembershipModel]:
        """Read current observations for a single user in one set query."""
        rows: Sequence[TelegramMembershipModel] = ()
        if promotion_ids:
            stmt = (
                select(self.table)
                .where(
                    col(self.table.promotion_id).in_(promotion_ids),
                    col(self.table.telegram_user_id) == telegram_user_id,
                )
                .execution_options(populate_existing=True)
            )
            result = await self.uow.execute(stmt)
            rows = result.scalars().all()
        return rows

    async def observe(self, row: TelegramMembershipModel) -> None:
        """Advance a single observation without replacing something newer."""
        statement = insert(self.table).values(row.to_row())
        await self.uow.execute(self._ordered(statement))

    async def observe_many(
        self, rows: Sequence[TelegramMembershipModel]
    ) -> None:
        """Advance a set of distinct observations in one write."""
        if rows:
            statement = insert(self.table).values(
                [row.to_row() for row in rows]
            )
            await self.uow.execute(self._ordered(statement))

    @staticmethod
    def _ordered(statement: Insert) -> Insert:
        new = statement.excluded
        old = TelegramMembershipTable.__table__.c
        return statement.on_conflict_do_update(
            constraint="uq_telegram_membership_user",
            set_={
                old.is_member: new.is_member,
                old.observed_at: new.observed_at,
                old.update_id: new.update_id,
                old.updated_at: func.now(),
            },
            where=or_(
                new.observed_at > old.observed_at,
                and_(
                    new.observed_at == old.observed_at,
                    func.coalesce(new.update_id, -1)
                    >= func.coalesce(old.update_id, -1),
                ),
            ),
        )
