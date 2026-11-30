from papilio.infra.db.repositories.backends.postgresql import (
    PGPersistenceRepository,
)
from sqlalchemy import func, select
from sqlmodel import col

from src.apps.telegram.appearance.content.domain.dtos.snapshots import (
    TelegramContentDefaults,
)
from src.apps.telegram.appearance.content.domain.models.db import (
    TelegramContentModel,
)
from src.apps.telegram.appearance.content.infra.pg.tables import (
    TelegramContentPresetTable,
    TelegramContentTable,
)


class TelegramContentRepository(PGPersistenceRepository[TelegramContentModel]):
    table = TelegramContentTable
    preset_order = (
        "welcome",
        "interaction",
        "presentation",
        "preferences",
        "shared_chats",
    )

    async def find_defaults(self) -> TelegramContentDefaults | None:
        """Read layered seeded presets in one selection."""
        table = TelegramContentPresetTable
        stmt = select(
            col(table.key), col(table.texts), col(table.buttons)
        ).where(col(table.key).in_(self.preset_order))
        result = await self.uow.execute(stmt)
        rows = {key: (texts, buttons) for key, texts, buttons in result.all()}
        defaults = None
        if rows:
            texts = {}
            buttons = {}
            for key in self.preset_order:
                if key in rows:
                    messages, styles = rows[key]
                    texts.update(messages)
                    buttons.update(styles)
            defaults = TelegramContentDefaults.model_validate(
                {"texts": texts, "buttons": buttons}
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
