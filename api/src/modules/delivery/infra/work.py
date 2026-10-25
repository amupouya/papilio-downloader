from datetime import datetime

from papilio.infra.db.repositories.backends.mysql import MySQLRepository
from sqlalchemy import select, update
from sqlalchemy.dialects.mysql import insert
from sqlmodel import col

from src.modules.delivery.domain.models import DeliveryWorkModel
from src.modules.delivery.domain.queued import WorkChange
from src.modules.delivery.infra.tables import (
    DeliveryStepTable,
    DeliveryWorkTable,
)


class DeliveryWorkRepository(MySQLRepository[DeliveryWorkModel]):
    table = DeliveryWorkTable

    async def stage_step(self, id: str, work: str, cursor: int) -> None:
        stmt = insert(DeliveryStepTable).values(
            id=id, work_id=work, cursor=cursor
        )
        await self.uow.execute(
            stmt.on_duplicate_key_update(id=stmt.inserted.id)
        )

    async def resolve(self, step: str) -> str | None:
        result = await self.uow.execute(
            select(col(DeliveryStepTable.work_id)).where(
                col(DeliveryStepTable.id) == step
            )
        )
        return result.scalar_one_or_none()

    async def read(
        self, id: str, lock: bool = False
    ) -> DeliveryWorkModel | None:
        stmt = select(self.table).where(col(self.table.id) == id)
        if lock:
            stmt = stmt.with_for_update().execution_options(
                populate_existing=True
            )
        row = (await self.uow.execute(stmt)).scalar_one_or_none()
        return (
            DeliveryWorkModel.model_validate(row.model_dump()) if row else None
        )

    async def stage(self, row: DeliveryWorkModel) -> None:
        stmt = insert(self.table).values(**row.model_dump())
        await self.uow.execute(
            stmt.on_duplicate_key_update(id=stmt.inserted.id)
        )

    async def change(self, id: str, change: WorkChange) -> None:
        await self.uow.execute(
            update(self.table)
            .where(col(self.table.id) == id)
            .values(**change.model_dump())
            .execution_options(synchronize_session=False)
        )

    async def stale(self, now: datetime) -> tuple[DeliveryWorkModel, ...]:
        rows = (
            await self.uow.execute(
                select(self.table)
                .where(
                    col(self.table.status) == "sending",
                    col(self.table.lease_until) < now,
                )
                .limit(20)
                .with_for_update(skip_locked=True)
            )
        ).scalars()
        return tuple(
            DeliveryWorkModel.model_validate(r.model_dump()) for r in rows
        )

    async def expire(self, ids: tuple[str, ...]) -> None:
        await self.uow.execute(
            update(self.table)
            .where(
                col(self.table.id).in_(ids),
                col(self.table.status) == "sending",
            )
            .values(status="unknown", attempt_token=None, lease_until=None)
        )
