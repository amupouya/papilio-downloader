"""Persist a bot start and its initial aggregate in one transaction."""

from papilio.infra.db.tools.decorators import transactional
from papilio.utils.dates import utc_now

from src.apps.core.users.totals.app.interfaces.services import IUserTotals

from ...domain.dtos.start import BotUserStart
from ...domain.models.records import UserProfileModel
from ...infra.pg.repositories.records import UserProfileRepository


class UserStartCommand:
    def __init__(
        self, profiles: UserProfileRepository, totals: IUserTotals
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
        profile = await self.profiles.save_start(
            UserProfileModel(
                telegram_user_id=data.telegram_user_id,
                first_name=data.first_name,
                last_name=data.last_name,
                username=data.username,
                last_started_at=utc_now(),
            )
        )
        await self.totals.initialize(profile.id)
        return profile
