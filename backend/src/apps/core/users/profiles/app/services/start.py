"""Persist a bot start and its initial aggregate in one transaction."""

from datetime import datetime

from papilio.infra.db.tools.decorators import transactional
from papilio.utils.dates import utc_now

from src.apps.core.users.profiles.app.interfaces.repositories import (
    IUserProfileRepository,
)
from src.apps.core.users.profiles.domain.models.db import UserProfileModel
from src.apps.core.users.totals.app.interfaces.services import IUserTotals

from ...domain.dtos.start import BotUserStart


class UserStartService:
    def __init__(
        self, profiles: IUserProfileRepository, totals: IUserTotals
    ) -> None:
        self.profiles = profiles
        self.totals = totals

    @transactional
    async def register(self, data: BotUserStart) -> UserProfileModel:
        """Save the start observation and initialize totals if absent.

        Args:
            data: Profile details associated with the authenticated update.

        Returns:
            The profile with its stable internal identity.
        """
        profile = await self._save(data, utc_now())
        return profile

    @transactional
    async def observe(self, data: BotUserStart) -> UserProfileModel:
        """Record the actor of a download or channel installation.

        Args:
            data: Identity observed in a Telegram update.
        Returns:
            The profile without updating its private start timestamp.
        """
        profile = await self._save(data, None)
        return profile

    async def _save(
        self, data: BotUserStart, started_at: datetime | None
    ) -> UserProfileModel:
        profile = await self.profiles.save_observation(
            UserProfileModel(
                telegram_user_id=data.telegram_user_id,
                first_name=data.first_name,
                last_name=data.last_name,
                username=data.username,
                last_started_at=started_at,
            )
        )
        await self.totals.initialize(profile.id)
        return profile
