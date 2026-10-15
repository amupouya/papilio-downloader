from papilio.infra.db.tools.decorators import transactional

from downloader_contracts.preferences import (
    MediaMode,
    PreferenceModeUpdate,
    PreferenceQualityUpdate,
    PreferenceUpdate,
    PreferenceView,
    QualityCeiling,
)
from src.modules.preferences.app.interfaces import PreferenceData
from src.modules.preferences.domain.models import UserPreferenceModel


class UserPreferences:
    """Own a user's optional persisted download choices."""

    def __init__(self, repository: PreferenceData):
        self.repository = repository

    @transactional
    async def get(self, owner: int) -> PreferenceView:
        preference = await self.repository.get(owner)
        result = PreferenceView()
        if preference is not None:
            result = PreferenceView(
                mode=MediaMode(preference.mode),
                max_height=QualityCeiling(preference.max_height)
                if preference.max_height is not None
                else None,
                configured=True,
            )
        return result

    @transactional
    async def set(
        self, owner: int, choice: PreferenceUpdate
    ) -> PreferenceView:
        preference = UserPreferenceModel(
            owner_id=owner,
            mode=choice.mode.value,
            max_height=choice.max_height.value
            if choice.max_height is not None
            else None,
        )
        await self.repository.save(preference)
        result = PreferenceView(
            mode=choice.mode, max_height=choice.max_height, configured=True
        )
        return result

    @transactional
    async def set_mode(
        self, owner: int, choice: PreferenceModeUpdate
    ) -> PreferenceView:
        preference = UserPreferenceModel(
            owner_id=owner, mode=choice.mode.value, max_height=None
        )
        await self.repository.save_mode(preference)
        result = await self.get(owner)
        return result

    @transactional
    async def set_quality(
        self, owner: int, choice: PreferenceQualityUpdate
    ) -> PreferenceView:
        preference = UserPreferenceModel(
            owner_id=owner,
            mode=MediaMode.AUTO.value,
            max_height=choice.max_height.value
            if choice.max_height is not None
            else None,
        )
        await self.repository.save_quality(preference)
        result = await self.get(owner)
        return result
