from papilio.infra.db.repositories.backends.postgresql import PGRepository
from sqlalchemy import select
from sqlmodel import col

from src.apps.telegram.appearance.content.domain.models.db import (
    TelegramImageModel,
)

from ..tables import TelegramImageTable


class TelegramImageRepository(PGRepository[TelegramImageModel]):
    table = TelegramImageTable

    async def find(
        self, bot_id: int, file_id: int
    ) -> TelegramImageModel | None:
        """Read one upload belonging to the selected bot."""
        result = await self.get_one(
            col(self.table.bot_id) == bot_id,
            col(self.table.file_id) == file_id,
        )
        return result

    async def owned_ids(self, bot_id: int, file_ids: set[int]) -> set[int]:
        """Select only file IDs owned by the bot in one set read."""
        stmt = select(col(self.table.file_id)).where(
            col(self.table.bot_id) == bot_id,
            col(self.table.file_id).in_(file_ids),
        )
        result = await self.uow.execute(stmt)
        return set(result.scalars().all())
