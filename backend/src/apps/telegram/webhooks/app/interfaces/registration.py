from typing import Protocol

from src.apps.telegram.bots.domain.results.accounts import TelegramBotAccess
from src.apps.telegram.webhooks.domain.dtos.registration import (
    TelegramWebhookRegistration,
)
from src.apps.telegram.webhooks.domain.results.observations import (
    TelegramWebhookObservation,
)


class ITelegramWebhooks(Protocol):
    async def current(self, bot_id: int) -> TelegramWebhookObservation: ...

    async def register(
        self, bot_id: int, data: TelegramWebhookRegistration
    ) -> None: ...

    async def register_access(
        self, access: TelegramBotAccess, data: TelegramWebhookRegistration
    ) -> None: ...

    async def remove(self, bot_id: int) -> None: ...


class ITelegramWebhookGateway(Protocol):
    async def observe(
        self, access: TelegramBotAccess
    ) -> TelegramWebhookObservation: ...

    async def register(
        self, access: TelegramBotAccess, data: TelegramWebhookRegistration
    ) -> bool: ...

    async def remove(self, access: TelegramBotAccess) -> bool: ...
