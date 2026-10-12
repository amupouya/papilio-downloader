from papilio.infra.db.repositories.backends.mysql import MySQLRepository
from sqlalchemy import select, update
from sqlalchemy.dialects.mysql import insert
from sqlmodel import col

from src.modules.delivery.domain.collections import (
    ItemChange,
    ItemPlan,
    ItemRecord,
)
from src.modules.delivery.domain.models import DeliveryItemModel
from src.modules.delivery.infra.tables import DeliveryItemTable


class ItemRepository(MySQLRepository[DeliveryItemModel]):
    table = DeliveryItemTable

    async def prepare(self, plans: tuple[ItemPlan, ...]) -> None:
        statement = insert(self.table).values(
            [plan.model_dump() for plan in plans]
        )
        await self.uow.execute(
            statement.on_duplicate_key_update(id=statement.inserted.id)
        )

    async def by_job(
        self, job: str, lock: bool = False
    ) -> tuple[ItemRecord, ...]:
        statement = (
            select(self.table)
            .where(col(self.table.job_id) == job)
            .order_by(col(self.table.item_index))
        )
        if lock:
            statement = statement.with_for_update()
        result = await self.uow.execute(
            statement.execution_options(populate_existing=True)
        )
        return tuple(
            ItemRecord(
                **{
                    key: getattr(row, key)
                    for key in ItemRecord.__dataclass_fields__
                }
            )
            for row in result.scalars()
        )

    async def change(self, id: str, change: ItemChange) -> None:
        await self.uow.execute(
            update(self.table)
            .where(col(self.table.id) == id)
            .values(**change.model_dump())
            .execution_options(synchronize_session=False)
        )
