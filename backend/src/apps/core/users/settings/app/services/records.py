from papilio.infra.db.tools.decorators import transactional

from ...domain.dtos.records import UserSettingsPatch
from ...domain.models.records import UserSettingsModel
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
