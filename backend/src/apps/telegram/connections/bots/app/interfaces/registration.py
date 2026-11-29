from typing import Protocol

from src.apps.telegram.connections.bots.domain.dtos.records import (
    TelegramBotWrite,
)
from src.apps.telegram.connections.bots.domain.enums.registration import (
    BotRegistrationError,
    BotRegistrationStatus,
)
from src.apps.telegram.connections.bots.domain.models.registration import (
    BotRegistrationModel,
)
from src.apps.telegram.connections.bots.domain.results.accounts import (
    TelegramBotIdentityCheck,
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


class IBotRegistrationCommand(Protocol):
    async def register(
        self, data: TelegramBotWrite
    ) -> BotRegistrationModel: ...


class IBotRegistrationPipeline(Protocol):
    async def verify(self, id: int) -> None: ...


class IBotRegistrationExecution(Protocol):
    async def prepare(self, id: int) -> BotRegistrationModel | None: ...

    async def complete(
        self, id: int, check: TelegramBotIdentityCheck, premium: bool | None
    ) -> None: ...
