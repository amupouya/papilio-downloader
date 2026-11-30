from papilio.infra.db.tools.decorators import transactional

from src.apps.core.users.profiles.app.interfaces.writes import IUserStart
from src.apps.telegram.connections.chats.domain.models.observations import (
    ChatInstallationObservation,
)

from .interfaces import IChatInstallationRecords


class ChatInstallations:
    def __init__(
        self, records: IChatInstallationRecords, profiles: IUserStart
    ) -> None:
        self.records = records
        self.profiles = profiles

    async def profile(self, bot_id: int, chat_id: int) -> int | None:
        """Read the installer associated with the active connection.

        Args:
            bot_id: Internal bot identity.
            chat_id: Telegram group or channel identity.
        Returns:
            Installer profile ID or None for an inactive connection.
        """
        profile_id = await self.records.profile(bot_id, chat_id)
        return profile_id

    @transactional
    async def observe(self, observation: ChatInstallationObservation) -> None:
        """Record an installation or revoke access to the chat.

        Args:
            observation: Bot membership and posting permission observation.
        """
        profile_id = None
        if observation.installer is not None:
            profile = await self.profiles.observe(observation.installer)
            profile_id = profile.id
        await self.records.observe(observation, profile_id)
