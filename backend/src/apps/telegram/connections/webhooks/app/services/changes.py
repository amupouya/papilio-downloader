from papilio.tools.checks import Checks

from src.apps.telegram.connections.webhooks.app.interfaces.changes import (
    IWebhookChangeRepository,
)
from src.apps.telegram.connections.webhooks.domain.models.changes import (
    TelegramWebhookChangeModel,
)


class WebhookChanges(Checks[TelegramWebhookChangeModel]):
    entity = "TelegramWebhookChange"

    def __init__(self, records: IWebhookChangeRepository) -> None:
        self.records = records

    async def get(self, bot_id: int, id: int) -> TelegramWebhookChangeModel:
        """Read the actual progress of a change under its own bot.

        Args:
            bot_id: Local bot identity.
            id: Stored change identity.
        Returns:
            The observed change.
        Raises:
            NotFoundException: The change is absent or belongs to another bot.
        """
        result = await self.records.owned(bot_id, id)
        return self._check_for_existence("id", id, result)
