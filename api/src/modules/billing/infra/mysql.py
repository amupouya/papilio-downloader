from datetime import datetime

from papilio.infra.db.repositories.backends.mysql import MySQLRepository
from sqlalchemy import select, update
from sqlalchemy.dialects.mysql import insert
from sqlmodel import col

from src.modules.billing.domain.models import (
    QuotaBucketModel,
    QuotaReservationModel,
    SubscriberModel,
)
from src.modules.billing.infra.tables import (
    QuotaBucketTable,
    QuotaReservationTable,
    SubscriberTable,
)


class SubscriberRepository(MySQLRepository[SubscriberModel]):
    table = SubscriberTable

    async def anchor(self, owner: int, now: datetime) -> datetime:
        stmt = insert(self.table).values(owner_id=owner, anchor=now)
        await self.uow.execute(
            stmt.on_duplicate_key_update(owner_id=stmt.inserted.owner_id)
        )
        result = await self.uow.execute(
            select(col(self.table.anchor))
            .where(
                col(self.table.owner_id) == owner,
            )
            .with_for_update()
        )
        return result.scalar_one()


class BucketRepository(MySQLRepository[QuotaBucketModel]):
    table = QuotaBucketTable

    async def current(
        self, owner: int, period: int, limit: int, expires: datetime
    ) -> QuotaBucketModel:
        stmt = insert(self.table).values(
            owner_id=owner,
            period_number=period,
            limit_bytes=limit,
            consumed=0,
            reserved=0,
            expires_at=expires,
        )
        await self.uow.execute(
            stmt.on_duplicate_key_update(owner_id=stmt.inserted.owner_id)
        )
        result = await self.uow.execute(
            select(self.table)
            .where(
                col(self.table.owner_id) == owner,
                col(self.table.period_number) == period,
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return result.scalar_one()

    async def adjust(self, id: int, reserved: int, consumed: int) -> None:
        await self.uow.execute(
            update(self.table)
            .where(col(self.table.id) == id)
            .values(
                reserved=col(self.table.reserved) + reserved,
                consumed=col(self.table.consumed) + consumed,
            )
            .execution_options(synchronize_session=False)
        )


class ReservationRepository(MySQLRepository[QuotaReservationModel]):
    table = QuotaReservationTable

    async def get(self, job_id: str) -> QuotaReservationModel:
        result = await self.uow.execute(
            select(self.table)
            .where(
                col(self.table.job_id) == job_id,
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return result.scalar_one()

    async def change(self, job_id: str, state: str, consumed: int) -> None:
        await self.uow.execute(
            update(self.table)
            .where(col(self.table.job_id) == job_id)
            .values(
                state=state,
                consumed=consumed,
            )
            .execution_options(synchronize_session=False)
        )
