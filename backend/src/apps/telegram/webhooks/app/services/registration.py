from src.apps.telegram.bots.app.interfaces.accounts import ITelegramBots
from src.apps.telegram.bots.domain.results.accounts import TelegramBotAccess
from src.apps.telegram.webhooks.app.interfaces.registration import (
    ITelegramWebhookGateway,
)
from src.apps.telegram.webhooks.app.validators.registration import (
    require_accepted,
)
from src.apps.telegram.webhooks.domain.dtos.registration import (
    TelegramWebhookRegistration,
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

    async def register(
        self, bot_id: int, data: TelegramWebhookRegistration
    ) -> None:
        """Register the operator's endpoint without dropping updates."""
        access = await self.bots.access(bot_id)
        await self.register_access(access, data)

    async def register_access(
        self, access: TelegramBotAccess, data: TelegramWebhookRegistration
    ) -> None:
        """Register using the same credential used to derive a managed secret.

        Args:
            access: Registered bot credential prepared by an authorized caller.
            data: Validated callback, secret and allowed update types.
        Returns:
            None after Telegram confirms the registration.
        """
        applied = await self.gateway.register(access, data)
        require_accepted(applied)

    async def remove(self, bot_id: int) -> None:
        """Remove the selected bot's webhook without dropping updates."""
        access = await self.bots.access(bot_id)
        applied = await self.gateway.remove(access)
        require_accepted(applied)
