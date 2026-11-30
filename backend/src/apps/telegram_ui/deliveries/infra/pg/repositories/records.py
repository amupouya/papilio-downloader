from collections.abc import Sequence
from datetime import datetime

from papilio.infra.db.repositories.backends.postgresql import (
    PGPersistenceRepository,
)
from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlmodel import col

from src.apps.telegram_ui.deliveries.domain.enums.status import DeliveryStatus
from src.apps.telegram_ui.deliveries.domain.models.db import (
    TelegramDeliveryModel,
)
from src.apps.telegram_ui.deliveries.infra.pg.tables import (
    TelegramDeliveryTable,
)


class TelegramDeliveryRepository(
    PGPersistenceRepository[TelegramDeliveryModel]
):
    table = TelegramDeliveryTable

    async def reserve(self, row: TelegramDeliveryModel) -> int | None:
        """Reserve a Telegram update once, returning its generated ID."""
        stmt = (
            insert(self.table)
            .values(row.to_row())
            .on_conflict_do_nothing(
                constraint="uq_telegram_delivery_mini_app"
                if row.mini_app_request_id is not None
                else "uq_telegram_delivery_update"
            )
            .returning(col(self.table.id))
        )
        result = await self.uow.execute(stmt)
        return result.scalar_one_or_none()

    async def attach(self, id: int, jobs: list[int], rejected: int) -> None:
        """Attach ordered Core jobs or record an empty admission."""
        stmt = (
            update(self.table)
            .where(col(self.table.id) == id)
            .values(
                job_ids=jobs,
                rejected=rejected,
                status=DeliveryStatus.WAITING
                if jobs
                else DeliveryStatus.EMPTY,
            )
        )
        await self.uow.execute(stmt)

    async def find_by_mini_app_key(
        self, bot_id: int, profile_id: int, request_id: int
    ) -> TelegramDeliveryModel | None:
        """Read an exact Mini App replay under the same bot and user."""
        result = await self.get_one(
            col(self.table.bot_id) == bot_id,
            col(self.table.profile_id) == profile_id,
            col(self.table.mini_app_request_id) == request_id,
        )
        return result

    async def remember_message(
        self, bot_id: int, profile_id: int, id: int, message_id: int
    ) -> DeliveryStatus | None:
        """Bind one bot-owned card without overwriting an existing binding."""
        stmt = (
            update(self.table)
            .where(
                col(self.table.id) == id,
                col(self.table.bot_id) == bot_id,
                col(self.table.profile_id) == profile_id,
                col(self.table.message_id).is_(None),
            )
            .values(message_id=message_id)
            .returning(col(self.table.status))
        )
        result = await self.uow.execute(stmt)
        return result.scalar_one_or_none()

    async def find_owned(
        self, bot_id: int, profile_id: int, id: int
    ) -> TelegramDeliveryModel | None:
        """Read one delivery only if both the bot and user own it."""
        result = await self.get_one(
            col(self.table.id) == id,
            col(self.table.bot_id) == bot_id,
            col(self.table.profile_id) == profile_id,
        )
        return result

    async def due(self, limit: int) -> Sequence[int]:
        """Read a bounded set of currently due IDs."""
        stmt = (
            select(col(self.table.id))
            .where(
                col(self.table.status) == DeliveryStatus.WAITING,
                col(self.table.due_at) <= func.now(),
            )
            .order_by(col(self.table.due_at), col(self.table.id))
            .limit(limit)
        )
        result = await self.uow.execute(stmt)
        return result.scalars().all()

    async def take(self, id: int) -> TelegramDeliveryModel | None:
        """Lock a due row for the current short preparation transaction."""
        stmt = (
            select(self.table)
            .where(
                col(self.table.id) == id,
                col(self.table.status) == DeliveryStatus.WAITING,
                col(self.table.due_at) <= func.now(),
            )
            .with_for_update(skip_locked=True)
        )
        result = await self.uow.execute(stmt)
        return result.scalar_one_or_none()

    async def postpone(self, id: int, due_at: datetime) -> None:
        """Move one locked pending row to its next check time."""
        stmt = (
            update(self.table)
            .where(
                col(self.table.id) == id,
                col(self.table.status) == DeliveryStatus.WAITING,
            )
            .values(due_at=due_at)
        )
        await self.uow.execute(stmt)

    async def finish(self, id: int, status: DeliveryStatus) -> bool:
        """Advance a locked or actively sending delivery."""
        previous = (
            DeliveryStatus.WAITING
            if status is DeliveryStatus.SENDING
            else DeliveryStatus.SENDING
        )
        stmt = (
            update(self.table)
            .where(
                col(self.table.id) == id, col(self.table.status) == previous
            )
            .values(status=status, updated_at=func.now())
            .returning(col(self.table.id))
        )
        result = await self.uow.execute(stmt)
        return result.scalar_one_or_none() is not None

    async def recover(self, cutoff: datetime, limit: int) -> None:
        """Mark interrupted external sends as unknown, with no replay."""
        due = (
            select(col(self.table.id))
            .where(
                col(self.table.status) == DeliveryStatus.SENDING,
                col(self.table.updated_at) < cutoff,
            )
            .order_by(col(self.table.updated_at), col(self.table.id))
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
        stmt = (
            update(self.table)
            .where(
                col(self.table.id).in_(due),
                col(self.table.status) == DeliveryStatus.SENDING,
            )
            .values(status=DeliveryStatus.UNKNOWN, updated_at=func.now())
        )
        await self.uow.execute(stmt)
