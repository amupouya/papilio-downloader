from typing import Protocol

from src.apps.telegram.bots.domain.results.accounts import TelegramBotAccess
from src.apps.telegram.webhooks.domain.results.observations import (
    WebhookObservationResult,
)


class IWebhookObservationQuery(Protocol):
    async def current(self, bot_id: int) -> WebhookObservationResult: ...


class ITelegramWebhookReader(Protocol):
    async def observe(
        self, access: TelegramBotAccess
    ) -> WebhookObservationResult: ...
