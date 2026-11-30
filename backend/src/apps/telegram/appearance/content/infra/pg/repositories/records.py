from papilio.infra.db.repositories.backends.postgresql import (
    PGPersistenceRepository,
)
from sqlalchemy import func, select
from sqlmodel import col

from src.apps.telegram.appearance.content.domain.dtos.snapshots import (
    TelegramContentDefaults,
)
from src.apps.telegram.appearance.content.domain.models.records import (
    TelegramContentModel,
)
from src.apps.telegram.appearance.content.infra.pg.tables import (
    TelegramContentPresetTable,
    TelegramContentTable,
)


class TelegramContentRepository(PGPersistenceRepository[TelegramContentModel]):
    table = TelegramContentTable

    async def find_defaults(self) -> TelegramContentDefaults | None:
        """Read both seeded presets in a single selection."""
        table = TelegramContentPresetTable
        stmt = select(col(table.texts), col(table.buttons)).where(
            col(table.key).in_(("welcome", "interaction"))
        )
        result = await self.uow.execute(stmt)
        rows = result.all()
        defaults = None
        if rows:
            defaults = TelegramContentDefaults.model_validate(
                {
                    "texts": {
                        key: value
                        for texts, _ in rows
                        for key, value in texts.items()
                    },
                    "buttons": {
                        key: value
                        for _, buttons in rows
                        for key, value in buttons.items()
                    },
                }
            )
        return defaults

    async def find_current(self, bot_id: int) -> TelegramContentModel | None:
        """Read the saved content, or None if it is absent."""
        stmt = (
            select(self.table)
            .where(col(self.table.bot_id) == bot_id)
            .execution_options(populate_existing=True)
        )
        result = await self.uow.execute(stmt)
        return result.scalar_one_or_none()

    async def save(self, record: TelegramContentModel) -> TelegramContentModel:
        """Replace the named content in one PostgreSQL upsert.

        Args:
            record: The complete intended text and image dictionaries.
        Returns:
            The written content with its existing identity.
        """
        columns = TelegramContentTable.__table__.c
        saved = await self.upsert(
            record,
            conflict_columns=[columns.bot_id],
            update_columns=[columns.texts, columns.images],
            changes={columns.updated_at: func.current_timestamp()},
        )
        return saved
