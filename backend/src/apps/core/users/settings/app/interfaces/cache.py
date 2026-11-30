from typing import Protocol

from src.apps.core.users.settings.domain.models.db import UserSettingsModel


class IUserSettingsCache(Protocol):
    async def find(self, profile_id: int, /) -> UserSettingsModel | None: ...

    async def store(
        self, profile_id: int, /, record: UserSettingsModel, ttl: int
    ) -> None: ...

    async def forget(self, profile_id: int, /) -> None: ...


class IUserSettingsCacheOwner(Protocol):
    @property
    def cache(self) -> IUserSettingsCache: ...
