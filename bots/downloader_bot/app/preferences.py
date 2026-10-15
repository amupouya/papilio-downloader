from typing import Protocol

from downloader_contracts.preferences import (
    PreferenceModeUpdate,
    PreferenceQualityUpdate,
    PreferenceView,
)


class IPreferenceRequests(Protocol):
    async def preferences(self, owner: int) -> PreferenceView: ...
    async def preference_mode(
        self, owner: int, body: PreferenceModeUpdate
    ) -> PreferenceView: ...
    async def preference_quality(
        self, owner: int, body: PreferenceQualityUpdate
    ) -> PreferenceView: ...
