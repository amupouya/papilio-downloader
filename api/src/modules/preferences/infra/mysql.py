from papilio.infra.db.repositories.backends.mysql import MySQLRepository
from sqlalchemy import column, select
from sqlmodel import col

from src.modules.preferences.domain.models import UserPreferenceModel
from src.modules.preferences.infra.tables import UserPreferenceTable


class PreferenceRepository(MySQLRepository[UserPreferenceModel]):
    table = UserPreferenceTable

    async def get(self, owner: int) -> UserPreferenceModel | None:
        result = await self.uow.execute(
            select(self.table).where(col(self.table.owner_id) == owner)
        )
        preference = result.scalar_one_or_none()
        return preference

    async def save(self, preference: UserPreferenceModel) -> None:
        await self.upsert(
            preference,
            update_columns=[column("mode"), column("max_height")],
        )

    async def save_mode(self, preference: UserPreferenceModel) -> None:
        await self.upsert(preference, update_columns=[column("mode")])

    async def save_quality(self, preference: UserPreferenceModel) -> None:
        await self.upsert(
            preference, update_columns=[column("max_height")]
        )
