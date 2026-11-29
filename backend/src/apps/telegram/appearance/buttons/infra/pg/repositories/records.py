from papilio.infra.db.repositories.backends.postgresql import (
    PGPersistenceRepository,
)
from sqlalchemy import func, select
from sqlmodel import col

from src.apps.telegram.appearance.buttons.domain.enums.keys import ButtonKey
from src.apps.telegram.appearance.buttons.domain.models.records import (
    TelegramButtonModel,
)
from src.apps.telegram.appearance.buttons.infra.pg.tables import (
    TelegramButtonTable,
)


class TelegramButtonRepository(PGPersistenceRepository[TelegramButtonModel]):
    table = TelegramButtonTable

    async def list(self, bot_id: int) -> tuple[TelegramButtonModel, ...]:
        """Read known preferences for one bot in one query."""
        stmt = select(self.table).where(
            col(self.table.bot_id) == bot_id,
            col(self.table.key).in_(tuple(ButtonKey)),
        )
        result = await self.uow.execute(stmt)
        return tuple(result.scalars())

    async def find(self, bot_id: int, key: str) -> TelegramButtonModel | None:
        """Read a button owned by the selected bot.

        Args:
            bot_id: Telegram bot identity.
            key: Stable button key.
        Returns:
            The saved preference or None.
        """
        stmt = select(self.table).where(
            col(self.table.bot_id) == bot_id, col(self.table.key) == key
        )
        result = await self.uow.execute(stmt)
        return result.scalar_one_or_none()

    async def save(self, record: TelegramButtonModel) -> TelegramButtonModel:
        """Atomically replace one preference by bot and key.

        Args:
            record: Full button preference for one bot.
        Returns:
            Persisted settings with a stable record ID.
        """
        columns = TelegramButtonTable.__table__.c
        saved = await self.upsert(
            record,
            conflict_columns=[columns.bot_id, columns.key],
            update_columns=[
                columns.style,
                columns.emoji,
                columns.custom_emoji_id,
            ],
            changes={columns.updated_at: func.current_timestamp()},
        )
        return saved
