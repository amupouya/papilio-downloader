from papilio.infra.db.repositories.backends.mysql import MySQLRepository
from sqlalchemy import select, update
from sqlalchemy.dialects.mysql import insert
from sqlmodel import col

from src.modules.billing.domain.tips import (
    PaymentSupportModel,
    TipModel,
    TipRefundModel,
)
from src.modules.billing.infra.tables import (
    PaymentSupportTable,
    TipGuardTable,
    TipRefundTable,
    TipTable,
)


class TipRepository(MySQLRepository[TipModel]):
    table = TipTable

    async def offset(self) -> int:
        result = await self.uow.execute(
            select(col(TipGuardTable.offset)).where(col(TipGuardTable.id) == 1)
        )
        return result.scalar_one()

    async def advance(self, expected: int, offset: int) -> None:
        await self.uow.execute(
            update(TipGuardTable)
            .where(
                col(TipGuardTable.id) == 1,
                col(TipGuardTable.offset) == expected,
            )
            .values(offset=offset)
        )

    async def gate(self) -> None:
        stmt = insert(TipGuardTable).values(id=1)
        await self.uow.execute(
            stmt.on_duplicate_key_update(id=stmt.inserted.id)
        )
        await self.uow.execute(
            select(TipGuardTable)
            .where(col(TipGuardTable.id) == 1)
            .with_for_update()
        )

    async def by_key(self, owner: int, key: str) -> TipModel | None:
        result = await self.uow.execute(
            select(self.table)
            .where(
                col(self.table.owner_id) == owner,
                col(self.table.request_key) == key,
            )
            .execution_options(populate_existing=True)
        )
        return result.scalar_one_or_none()

    async def get(self, id: str) -> TipModel | None:
        result = await self.uow.execute(
            select(self.table)
            .where(col(self.table.id) == id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return result.scalar_one_or_none()

    async def authorize(self, id: str, query_id: str) -> None:
        await self.uow.execute(
            update(self.table)
            .where(col(self.table.id) == id)
            .values(state="checkout", checkout_id=query_id)
            .execution_options(synchronize_session=False)
        )

    async def charge(self, id: str) -> TipModel | None:
        result = await self.uow.execute(
            select(self.table).where(col(self.table.charge_id) == id)
        )
        return result.scalar_one_or_none()

    async def receipt(self, id: str, charge: str, refunded: bool) -> None:
        await self.uow.execute(
            update(self.table)
            .where(col(self.table.id) == id)
            .values(
                charge_id=charge,
                refunded=refunded,
                state="refunded" if refunded else "paid",
            )
            .execution_options(synchronize_session=False)
        )


class PaymentSupportRepository(MySQLRepository[PaymentSupportModel]):
    table = PaymentSupportTable

    async def page(self, offset: int) -> list[PaymentSupportModel]:
        result = await self.uow.execute(
            select(self.table)
            .order_by(col(self.table.created_at), col(self.table.id))
            .offset(offset)
            .limit(100)
        )
        return list(result.scalars())


class TipRefundRepository(MySQLRepository[TipRefundModel]):
    table = TipRefundTable

    async def get(self, charge: str) -> TipRefundModel | None:
        result = await self.uow.execute(
            select(self.table)
            .where(col(self.table.charge_id) == charge)
            .execution_options(populate_existing=True)
        )
        return result.scalar_one_or_none()
