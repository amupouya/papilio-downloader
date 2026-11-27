from typing import Protocol

from src.apps.telegram.bots.domain.results.accounts import TelegramBotAccess
from src.apps.telegram.webhooks.domain.results.changes import WebhookTarget
from src.apps.telegram.webhooks.domain.results.observations import (
    TelegramWebhookObservation,
)
from src.shared.messenger.changes import TelegramChangeStatus


class ITelegramWebhooks(Protocol):
    async def current(self, bot_id: int) -> TelegramWebhookObservation: ...


class ITelegramWebhookGateway(Protocol):
    async def observe(
        self, access: TelegramBotAccess
    ) -> TelegramWebhookObservation: ...

    async def register(
        self, access: TelegramBotAccess, target: WebhookTarget
    ) -> TelegramChangeStatus: ...

    async def remove(
        self, access: TelegramBotAccess
    ) -> TelegramChangeStatus: ...
