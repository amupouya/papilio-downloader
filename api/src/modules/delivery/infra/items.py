from papilio.infra.db.repositories.backends.mysql import MySQLRepository
from sqlalchemy import func, select, update
from sqlalchemy.dialects.mysql import insert
from sqlmodel import col

from src.modules.delivery.domain.collections import (
    DeliveredOrigin,
    ItemChange,
    ItemPlan,
    ItemRecord,
)
from src.modules.delivery.domain.models import DeliveryItemModel
from src.modules.delivery.infra.tables import DeliveryItemTable


class ItemRepository(MySQLRepository[DeliveryItemModel]):
    table = DeliveryItemTable

    async def origins(self, owner: int) -> tuple[DeliveredOrigin, ...]:
        authority = func.lower(
            func.substring_index(self.table.origin_url, "/", 3)
        )
        result = await self.uow.execute(
            select(authority, func.count())
            .where(
                col(self.table.owner_id) == owner,
                col(self.table.status) == "sent",
                col(self.table.receipt) > 0,
                col(self.table.origin_url).is_not(None),
            )
            .group_by(authority)
        )
        return tuple(
            DeliveredOrigin(url, int(count)) for url, count in result.all()
        )

    async def known_origins(
        self, owner: int, urls: tuple[str, ...]
    ) -> tuple[str, ...]:
        if not urls:
            return ()
        result = await self.uow.execute(
            select(col(self.table.origin_url).distinct()).where(
                col(self.table.owner_id) == owner,
                col(self.table.origin_url).in_(urls),
                col(self.table.status).in_(("sent", "unknown")),
            )
        )
        return tuple(url for url in result.scalars() if url is not None)

    async def retryable_origins(
        self, owner: int, job: str
    ) -> tuple[str, ...]:
        result = await self.uow.execute(
            select(col(self.table.origin_url))
            .where(
                col(self.table.owner_id) == owner,
                col(self.table.job_id) == job,
                col(self.table.status).in_(("rejected", "pending")),
                col(self.table.origin_url).is_not(None),
            )
            .order_by(col(self.table.item_index))
        )
        return tuple(url for url in result.scalars() if url is not None)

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
