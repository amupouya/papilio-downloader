from papilio.infra.db.repositories.backends.postgresql import (
    PGPersistenceRepository,
)
from sqlalchemy import func, select
from sqlmodel import col

from src.apps.telegram.appearance.settings.domain.models.records import (
    TelegramSettingModel,
)
from src.apps.telegram.appearance.settings.infra.pg.tables import (
    TelegramSettingTable,
)


class TelegramSettingRepository(PGPersistenceRepository[TelegramSettingModel]):
    table = TelegramSettingTable

    async def find_current(self, bot_id: int) -> TelegramSettingModel | None:
        """Read the selected bot's settings from the current database snapshot.

        Returns:
            Materialized appearance, or None when no row exists.
        """
        stmt = (
            select(self.table)
            .where(col(self.table.bot_id) == bot_id)
            .execution_options(populate_existing=True)
        )
        result = await self.uow.execute(stmt)
        return result.scalar_one_or_none()

    async def save(self, record: TelegramSettingModel) -> TelegramSettingModel:
        """Atomically insert or replace the same global appearance.

        Args:
            record: Full settings with explicit optional values.
        Returns:
            The written record with database timestamps.
        """
        columns = TelegramSettingTable.__table__.c
        saved = await self.upsert(
            record,
            conflict_columns=[columns.bot_id],
            update_columns=[
                columns.name,
                columns.description,
                columns.mini_app_url,
                columns.delete_after_save,
                columns.ph_delete_after_seconds,
            ],
            changes={columns.updated_at: func.current_timestamp()},
        )
        return saved
