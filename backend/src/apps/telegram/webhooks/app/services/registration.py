from src.apps.telegram.bots.app.interfaces.accounts import ITelegramBots
from src.apps.telegram.webhooks.app.interfaces.registration import (
    ITelegramWebhookGateway,
)
from src.apps.telegram.webhooks.domain.results.observations import (
    TelegramWebhookObservation,
)


class TelegramWebhooks:
    def __init__(
        self, bots: ITelegramBots, gateway: ITelegramWebhookGateway
    ) -> None:
        self.bots = bots
        self.gateway = gateway

    async def current(self, bot_id: int) -> TelegramWebhookObservation:
        """Observe the selected bot's active webhook and pending updates."""
        access = await self.bots.access(bot_id)
        observation = await self.gateway.observe(access)
        return observation
