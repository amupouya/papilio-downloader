from datetime import datetime
from typing import Protocol

from src.apps.telegram.connections.webhooks.domain.models.changes import (
    TelegramWebhookChangeModel,
)
from src.apps.telegram.connections.webhooks.domain.results.changes import (
    WebhookClaim,
    WebhookTarget,
)
from src.shared.messenger.changes import TelegramChangeStatus


class IWebhookChangeService(Protocol):
    async def submit(
        self, bot_id: int, target: WebhookTarget | None
    ) -> TelegramWebhookChangeModel: ...


class IWebhookChangeRepository(Protocol):
    async def create(
        self, data: TelegramWebhookChangeModel
    ) -> TelegramWebhookChangeModel: ...

    async def get_by_id(
        self, id: int
    ) -> TelegramWebhookChangeModel | None: ...

    async def owned(
        self, bot_id: int, id: int
    ) -> TelegramWebhookChangeModel | None: ...

    async def claim(
        self,
        id: int,
        *,
        expected: TelegramChangeStatus,
        status: TelegramChangeStatus,
    ) -> TelegramWebhookChangeModel | None: ...

    async def finish(
        self,
        id: int,
        *,
        expected: TelegramChangeStatus,
        status: TelegramChangeStatus,
        stale_before: datetime | None = None,
    ) -> None: ...


class IWebhookChangeExecution(Protocol):
    async def claim(self, id: int) -> WebhookClaim: ...

    async def finish(self, id: int, status: TelegramChangeStatus) -> None: ...


class IWebhookChangePipeline(Protocol):
    async def apply(self, id: int) -> bool: ...
