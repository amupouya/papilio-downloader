from typing import Protocol

from src.apps.telegram.connections.bots.domain.results.accounts import (
    TelegramBotAccess,
)

from ...domain.results.observations import (
    WebhookObservationResult,
)


class IWebhookObservationReaderService(Protocol):
    async def current(self, bot_id: int) -> WebhookObservationResult: ...


class ITelegramWebhookReader(Protocol):
    async def observe(
        self, access: TelegramBotAccess
    ) -> WebhookObservationResult: ...
