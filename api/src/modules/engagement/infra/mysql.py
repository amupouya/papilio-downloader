from datetime import datetime

from papilio.infra.db.repositories.backends.mysql import MySQLRepository
from sqlalchemy import func, or_, select, update
from sqlalchemy.dialects.mysql import insert
from sqlmodel import col

from src.modules.engagement.domain.models import (
    AudienceModel,
    ReminderCampaignModel,
    ReminderDeliveryModel,
)
from src.modules.engagement.infra.tables import (
    AudienceTable,
    ReminderCampaignTable,
    ReminderDeliveryTable,
)


class AudienceRepository(MySQLRepository[AudienceModel]):
    table = AudienceTable


class CampaignRepository(MySQLRepository[ReminderCampaignModel]):
    table = ReminderCampaignTable


class ReminderRepository(MySQLRepository[ReminderDeliveryModel]):
    table = ReminderDeliveryTable


class EngagementStore:
    def __init__(
        self,
        audience: AudienceRepository,
        campaigns: CampaignRepository,
        deliveries: ReminderRepository,
    ):
        self.people, self.campaigns, self.deliveries = (
            audience,
            campaigns,
            deliveries,
        )
        self.uow = audience.uow

    async def register(self, owner: int) -> None:
        stmt = insert(AudienceTable).values(
            owner_id=owner, enabled=True, blocked=False
        )
        await self.uow.execute(stmt.on_duplicate_key_update(blocked=False))

    async def audience(
        self, owner: int, lock: bool = False
    ) -> AudienceModel | None:
        q = select(AudienceTable).where(col(AudienceTable.owner_id) == owner)
        if lock:
            q = q.with_for_update().execution_options(populate_existing=True)
        return (await self.uow.execute(q)).scalar_one_or_none()

    async def save_audience(self, row: AudienceModel) -> None:
        await self.uow.execute(
            update(AudienceTable)
            .where(col(AudienceTable.owner_id) == row.owner_id)
            .values(enabled=row.enabled, blocked=row.blocked)
        )

    async def maximum(self) -> int:
        return (
            await self.uow.execute(
                select(func.max(col(AudienceTable.owner_id)))
            )
        ).scalar_one() or 0

    async def members(self, after: int, ceiling: int, limit: int) -> list[int]:
        q = (
            select(col(AudienceTable.owner_id))
            .where(
                col(AudienceTable.owner_id) > after,
                col(AudienceTable.owner_id) <= ceiling,
                col(AudienceTable.enabled).is_(True),
                col(AudienceTable.blocked).is_(False),
            )
            .order_by(col(AudienceTable.owner_id))
            .limit(limit)
        )
        return list((await self.uow.execute(q)).scalars())

    async def campaign(
        self, new: ReminderCampaignModel
    ) -> ReminderCampaignModel:
        stmt = insert(ReminderCampaignTable).values(**new.model_dump())
        await self.uow.execute(
            stmt.on_duplicate_key_update(id=stmt.inserted.id)
        )
        return (
            await self.uow.execute(
                select(ReminderCampaignTable)
                .where(col(ReminderCampaignTable.id) == new.id)
                .with_for_update()
                .execution_options(populate_existing=True)
            )
        ).scalar_one()

    async def save_campaign(self, row: ReminderCampaignModel) -> None:
        await self.uow.execute(
            update(ReminderCampaignTable)
            .where(col(ReminderCampaignTable.id) == row.id)
            .values(
                cursor=row.cursor,
                batch=row.batch,
                planned=row.planned,
                next_batch_at=row.next_batch_at,
            )
        )

    async def insert_deliveries(
        self, rows: list[ReminderDeliveryModel]
    ) -> None:
        if rows:
            stmt = insert(ReminderDeliveryTable).values(
                [r.model_dump() for r in rows]
            )
            await self.uow.execute(
                stmt.on_duplicate_key_update(id=stmt.inserted.id)
            )

    async def next_delivery(
        self, now: datetime
    ) -> ReminderDeliveryModel | None:
        q = (
            select(ReminderDeliveryTable)
            .where(
                col(ReminderDeliveryTable.status) == "queued",
                col(ReminderDeliveryTable.due_at) <= now,
                col(ReminderDeliveryTable.deadline) > now,
            )
            .order_by(
                col(ReminderDeliveryTable.due_at),
                col(ReminderDeliveryTable.id),
            )
            .limit(1)
            .with_for_update(skip_locked=True)
            .execution_options(populate_existing=True)
        )
        return (await self.uow.execute(q)).scalar_one_or_none()

    async def delivery(self, id: str) -> ReminderDeliveryModel | None:
        return (
            await self.uow.execute(
                select(ReminderDeliveryTable)
                .where(col(ReminderDeliveryTable.id) == id)
                .with_for_update()
                .execution_options(populate_existing=True)
            )
        ).scalar_one_or_none()

    async def save_delivery(self, row: ReminderDeliveryModel) -> None:
        await self.uow.execute(
            update(ReminderDeliveryTable)
            .where(col(ReminderDeliveryTable.id) == row.id)
            .values(**row.model_dump(exclude={"id"}))
        )

    async def stale(self, now: datetime) -> list[ReminderDeliveryModel]:
        q = (
            select(ReminderDeliveryTable)
            .where(
                or_(
                    (
                        col(ReminderDeliveryTable.status).in_(
                            ["checking", "sending"]
                        )
                    )
                    & (col(ReminderDeliveryTable.lease_until) < now),
                    (col(ReminderDeliveryTable.status) == "queued")
                    & (col(ReminderDeliveryTable.deadline) <= now),
                )
            )
            .limit(100)
            .with_for_update(skip_locked=True)
            .execution_options(populate_existing=True)
        )
        return list((await self.uow.execute(q)).scalars())
