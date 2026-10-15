from typing import Protocol

from downloader_contracts.preferences import (
    PreferenceModeUpdate,
    PreferenceQualityUpdate,
    PreferenceUpdate,
    PreferenceView,
)
from src.modules.preferences.domain.models import UserPreferenceModel


class PreferenceData(Protocol):
    async def get(self, owner: int) -> UserPreferenceModel | None: ...
    async def save(self, preference: UserPreferenceModel) -> None: ...
    async def save_mode(self, preference: UserPreferenceModel) -> None: ...
    async def save_quality(self, preference: UserPreferenceModel) -> None: ...


class IUserPreferences(Protocol):
    async def get(self, owner: int) -> PreferenceView: ...
    async def set(
        self, owner: int, choice: PreferenceUpdate
    ) -> PreferenceView: ...

    async def set_mode(
        self, owner: int, choice: PreferenceModeUpdate
    ) -> PreferenceView: ...
    async def set_quality(
        self, owner: int, choice: PreferenceQualityUpdate
    ) -> PreferenceView: ...
