from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramBots,
)
from src.apps.telegram.connections.webhooks.domain.models.observations import (
    WebhookObservationResult,
)

from ..interfaces.observations import ITelegramWebhookReader


class WebhookObservationReaderService:
    def __init__(
        self, bots: ITelegramBots, reader: ITelegramWebhookReader
    ) -> None:
        self.bots = bots
        self.reader = reader

    async def current(self, bot_id: int) -> WebhookObservationResult:
        """Read the remote webhook after resolving the local bot credential.

        Args:
            bot_id: Local bot identity selected by the caller.
        Returns:
            Telegram diagnostics or a typed failure from the provider reader.
            An observed empty webhook remains a successful result.
        Raises:
            NotFoundException: The local bot does not exist.
            CancelledError: The caller cancelled the observation.
        """
        access = await self.bots.access(bot_id)
        observation = await self.reader.observe(access)
        return observation
