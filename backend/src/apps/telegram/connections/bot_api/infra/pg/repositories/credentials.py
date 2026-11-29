from papilio.infra.db.repositories.backends.postgresql import (
    PGPersistenceRepository,
)
from sqlalchemy import func, literal_column, select
from sqlmodel import col

from src.apps.telegram.connections.bot_api.domain.models.credentials import (
    BotAPISettingsModel,
)
from src.apps.telegram.connections.bot_api.infra.pg.tables import (
    BotAPISettingsTable,
)


class BotAPISettingsRepository(PGPersistenceRepository[BotAPISettingsModel]):
    table = BotAPISettingsTable

    async def api_id(self) -> int | None:
        """Read the configured application ID without selecting the hash."""
        result = await self.uow.execute(select(col(self.table.api_id)))
        return result.scalar_one_or_none()

    async def current(self) -> BotAPISettingsModel | None:
        """Read the singleton record for the credential launcher."""
        result = await self.uow.execute(select(self.table))
        return result.scalar_one_or_none()

    async def save(self, record: BotAPISettingsModel) -> BotAPISettingsModel:
        """Insert or replace both credential fields in the same write."""
        columns = BotAPISettingsTable.__table__.c
        saved = await self.upsert(
            record,
            conflict_columns=[literal_column("(true)")],
            update_columns=[columns.api_id, columns.encrypted_hash],
            changes={columns.updated_at: func.current_timestamp()},
        )
        return saved
