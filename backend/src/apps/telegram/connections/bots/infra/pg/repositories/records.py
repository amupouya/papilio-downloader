from collections.abc import Sequence
from datetime import datetime

from papilio.infra.db.repositories.backends.postgresql import (
    PGPersistenceRepository,
)
from papilio.schemas.results import PagedType
from sqlalchemy import func, select
from sqlmodel import col

from src.apps.telegram.connections.bots.domain.models.records import (
    TelegramBotModel,
)
from src.apps.telegram.connections.bots.domain.results.accounts import (
    TelegramBotObservation,
)
from src.apps.telegram.connections.bots.infra.pg.tables import TelegramBotTable


class TelegramBotRepository(PGPersistenceRepository[TelegramBotModel]):
    table = TelegramBotTable

    async def page(
        self, *, limit: int, offset: int
    ) -> PagedType[TelegramBotModel]:
        """Read one bounded page, ordered by stable local identity."""
        result = await self.get_page(
            order_by=[TelegramBotTable.__table__.c.id],
            limit=limit,
            offset=offset,
        )
        return result

    async def save(self, record: TelegramBotModel) -> TelegramBotModel:
        """Save one confirmed connection, retaining an existing local ID."""
        cols = TelegramBotTable.__table__.c
        result = await self.upsert(
            record,
            conflict_columns=[cols.telegram_id],
            update_columns=[
                cols.name,
                cols.username,
                cols.inline_queries,
                cols.owner_telegram_id,
                cols.owner_premium,
                cols.connected,
                cols.checked_at,
                cols.ciphertext,
            ],
            changes={cols.updated_at: func.current_timestamp()},
        )
        return result

    async def due(
        self, cutoff: datetime, *, limit: int
    ) -> Sequence[TelegramBotModel]:
        """Read one batch of bots with the oldest observations first."""
        stmt = (
            select(self.table)
            .where(col(self.table.checked_at) <= cutoff)
            .order_by(col(self.table.checked_at), col(self.table.id))
            .limit(limit)
        )
        result = await self.uow.execute(stmt)
        return result.scalars().all()

    async def record_observations(
        self, results: Sequence[TelegramBotObservation]
    ) -> int:
        """Write observations for the exact observed credential."""
        cols = TelegramBotTable.__table__.c
        updated = await self.bulk_update(
            [
                {
                    "id": item.id,
                    "ciphertext": item.ciphertext,
                    "name": item.name,
                    "username": item.username,
                    "inline_queries": item.inline_queries,
                    "owner_premium": item.owner_premium,
                    "connected": item.connected,
                    "checked_at": item.checked_at,
                    "updated_at": item.checked_at,
                }
                for item in results
            ],
            key_columns=[cols.id, cols.ciphertext],
            update_columns=[
                cols.name,
                cols.username,
                cols.inline_queries,
                cols.owner_premium,
                cols.connected,
                cols.checked_at,
                cols.updated_at,
            ],
        )
        return len(updated)
