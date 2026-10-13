from datetime import datetime

from papilio.infra.db.repositories.backends.mysql import MySQLRepository
from sqlalchemy import select, update
from sqlalchemy.dialects.mysql import insert
from sqlmodel import col

from downloader_contracts.messaging import Message
from src.modules.messaging.outbox.domain.models import OutboxModel
from src.modules.messaging.outbox.infra.tables import OutboxTable


class OutboxRepository(MySQLRepository[OutboxModel]):
    table = OutboxTable

    async def add(self, messages: tuple[Message, ...], now: datetime) -> None:
        if not messages:
            return
        statement = insert(self.table).values(
            [
                dict(
                    id=m.id,
                    group_name=m.group,
                    kind=m.kind,
                    aggregate_id=m.aggregate_id,
                    acknowledged=False,
                    next_attempt_at=now.replace(microsecond=0),
                    created_at=now,
                )
                for m in messages
            ]
        )
        # Updating the existing key with itself never rewrites an envelope.
        await self.uow.execute(
            statement.on_duplicate_key_update(id=col(self.table.id))
        )

        result = await self.uow.execute(
            select(self.table)
            .where(col(self.table.id).in_([m.id for m in messages]))
            .execution_options(populate_existing=True)
        )
        stored = {
            r.id: Message(r.id, r.group_name, r.kind, r.aggregate_id)
            for r in result.scalars()
        }
        if any(stored.get(m.id) != m for m in messages):
            raise ValueError("outbox_message_conflict")

    async def get(self, id: str) -> Message | None:
        result = await self.uow.execute(
            select(self.table)
            .where(col(self.table.id) == id)
            .execution_options(populate_existing=True)
        )
        row = result.scalar_one_or_none()
        return (
            Message(row.id, row.group_name, row.kind, row.aggregate_id)
            if row
            else None
        )

    async def claim(
        self, now: datetime, until: datetime, limit: int, id: str | None = None
    ) -> tuple[Message, ...]:
        statement = select(self.table).where(
            col(self.table.acknowledged).is_(False),
            col(self.table.next_attempt_at) <= now,
        )
        if id is not None:
            statement = statement.where(col(self.table.id) == id)
        result = await self.uow.execute(
            statement.order_by(
                col(self.table.next_attempt_at), col(self.table.id)
            )
            .limit(limit)
            .with_for_update(skip_locked=True)
            .execution_options(populate_existing=True)
        )
        rows = tuple(result.scalars())
        if rows:
            await self.uow.execute(
                update(self.table)
                .where(col(self.table.id).in_([r.id for r in rows]))
                .values(next_attempt_at=until)
                .execution_options(synchronize_session=False)
            )
        return tuple(
            Message(r.id, r.group_name, r.kind, r.aggregate_id) for r in rows
        )

    async def defer(self, id: str, until: datetime) -> None:
        await self.uow.execute(
            update(self.table)
            .where(
                col(self.table.id) == id,
                col(self.table.acknowledged).is_(False),
            )
            .values(next_attempt_at=until)
            .execution_options(synchronize_session=False)
        )

    async def acknowledge(self, id: str) -> None:
        await self.uow.execute(
            update(self.table)
            .where(col(self.table.id) == id)
            .values(acknowledged=True)
            .execution_options(synchronize_session=False)
        )

    async def resume(self, ids: tuple[str, ...], now: datetime) -> None:
        if ids:
            await self.uow.execute(
                update(self.table)
                .where(
                    col(self.table.id).in_(ids),
                    col(self.table.acknowledged).is_(False),
                )
                .values(next_attempt_at=now.replace(microsecond=0))
                .execution_options(synchronize_session=False)
            )
