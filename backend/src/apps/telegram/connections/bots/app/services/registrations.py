from papilio.tools.checks import Checks

from src.apps.telegram.connections.bots.app.interfaces.registration import (
    IBotRegistrationRecords,
)
from src.apps.telegram.connections.bots.domain.models.registration import (
    BotRegistrationModel,
)


class BotRegistrations(Checks[BotRegistrationModel]):
    entity = "BotRegistration"

    def __init__(self, records: IBotRegistrationRecords) -> None:
        self.records = records

    async def get(self, id: int) -> BotRegistrationModel:
        """Read a stored registration attempt.

        Args:
            id: Local registration identity.
        Returns:
            Current registration record.
        Raises:
            NotFoundException: The attempt does not exist.
        """
        record = await self.records.get_by_id(id)
        return self._check_for_existence("id", id, record)
