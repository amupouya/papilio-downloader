from src.apps.core.users.settings.domain.models.db import UserSettingsModel

from ..decorators.records import cache
from ..interfaces.cache import IUserSettingsCache
from ..interfaces.records import IUserSettingsRecords


class UserSettingsReaderService:
    def __init__(
        self, records: IUserSettingsRecords, cache: IUserSettingsCache
    ) -> None:
        self.records = records
        self.cache = cache

    @cache.by_profile
    async def read(self, profile_id: int) -> UserSettingsModel:
        """Read the effective settings for an existing profile."""
        record = await self.records.find(profile_id)
        return record or UserSettingsModel(id=profile_id)
