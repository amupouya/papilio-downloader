from papilio.infra.db.repositories.backends.postgresql import (
    PGPersistenceRepository,
)
from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert
from sqlmodel import col

from src.apps.core.users.settings.domain.dtos.preferences import (
    UserSettingsPatch,
)
from src.apps.core.users.settings.domain.models.db import UserSettingsModel

from ..tables import UserSettingsTable


class UserSettingsRepository(PGPersistenceRepository[UserSettingsModel]):
    table = UserSettingsTable

    async def find(self, profile_id: int) -> UserSettingsModel | None:
        """Read the optional settings row for this profile."""
        result = await self.get_by_id(profile_id)
        return result

    async def save(
        self, profile_id: int, patch: UserSettingsPatch
    ) -> UserSettingsModel:
        """Apply only the supplied fields in one conflict-safe request."""
        values = patch.model_dump(mode="json", exclude_unset=True)
        stmt = (
            insert(self.table)
            .values(id=profile_id, **values)
            .on_conflict_do_update(
                index_elements=[col(UserSettingsTable.id)],
                set_={**values, "updated_at": func.now()},
            )
            .returning(self.table)
            .execution_options(populate_existing=True)
        )
        result = await self.uow.execute(stmt)
        return result.scalar_one()
