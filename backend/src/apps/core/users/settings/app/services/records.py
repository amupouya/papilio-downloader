from papilio.infra.db.tools.decorators import transactional

from src.apps.core.users.settings.domain.dtos.preferences import (
    UserSettingsPatch,
)
from src.apps.core.users.settings.domain.models.db import UserSettingsModel

from ..decorators.records import forget
from ..interfaces.cache import IUserSettingsCache
from ..interfaces.records import IUserSettingsRecords


class UserSettings:
    def __init__(
        self, records: IUserSettingsRecords, cache: IUserSettingsCache
    ) -> None:
        self.records = records
        self.cache = cache

    @forget.one
    @transactional
    async def save(
        self, profile_id: int, patch: UserSettingsPatch
    ) -> UserSettingsModel:
        """Apply the explicit choices to this profile's settings."""
        record = await self.records.save(profile_id, patch)
        return record
