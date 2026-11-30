from typing import Protocol

from src.apps.telegram.connections.bots.domain.dtos.bots import (
    TelegramBotWrite,
)
from src.apps.telegram.connections.bots.domain.enums.registration import (
    BotRegistrationError,
    BotRegistrationStatus,
)
from src.apps.telegram.connections.bots.domain.models.db import (
    BotRegistrationModel,
)


class IBotRegistrationRecords(Protocol):
    async def create(
        self, data: BotRegistrationModel
    ) -> BotRegistrationModel: ...

    async def get_by_id(self, id: int) -> BotRegistrationModel | None: ...

    async def find_pending(
        self, id: int, status: BotRegistrationStatus
    ) -> BotRegistrationModel | None: ...

    async def lock_pending(
        self, id: int, status: BotRegistrationStatus
    ) -> BotRegistrationModel | None: ...

    async def finish(
        self,
        id: int,
        *,
        status: BotRegistrationStatus,
        bot_id: int | None,
        error_code: BotRegistrationError | None,
    ) -> None: ...


class IBotRegistrationService(Protocol):
    async def register(
        self, data: TelegramBotWrite
    ) -> BotRegistrationModel: ...


class IBotRegistrationPipeline(Protocol):
    async def verify(self, id: int) -> None: ...
