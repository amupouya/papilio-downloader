from typing import Protocol

from src.apps.core.users.settings.domain.dtos.preferences import (
    UserSettingsPatch,
)
from src.apps.core.users.settings.domain.models.db import UserSettingsModel


class IUserSettingsRecords(Protocol):
    async def find(self, profile_id: int) -> UserSettingsModel | None: ...

    async def save(
        self, profile_id: int, patch: UserSettingsPatch
    ) -> UserSettingsModel: ...


class IUserSettingsReaderService(Protocol):
    async def read(self, profile_id: int) -> UserSettingsModel: ...


class IUserSettings(Protocol):
    async def save(
        self, profile_id: int, patch: UserSettingsPatch
    ) -> UserSettingsModel: ...
