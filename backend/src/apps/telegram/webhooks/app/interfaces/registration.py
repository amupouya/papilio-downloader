from typing import Protocol

from src.apps.telegram.bots.domain.results.accounts import TelegramBotAccess
from src.apps.telegram.webhooks.domain.results.changes import WebhookTarget
from src.shared.messenger.changes import TelegramChangeStatus


class ITelegramWebhookGateway(Protocol):
    async def register(
        self, access: TelegramBotAccess, target: WebhookTarget
    ) -> TelegramChangeStatus: ...

    async def remove(
        self, access: TelegramBotAccess
    ) -> TelegramChangeStatus: ...
