from collections.abc import Sequence
from datetime import datetime
from typing import Protocol

from papilio.schemas.results import PagedType
from pydantic import Secret, SecretStr

from src.apps.telegram.connections.bots.domain.dtos.records import (
    TelegramBotPage,
)
from src.apps.telegram.connections.bots.domain.models.records import (
    TelegramBotModel,
)
from src.apps.telegram.connections.bots.domain.results.accounts import (
    TelegramBotAccess,
    TelegramBotIdentityCheck,
    TelegramBotObservation,
)


class ITelegramAccountGateway(Protocol):
    async def identify(
        self, access: TelegramBotAccess
    ) -> TelegramBotIdentityCheck: ...

    async def owner_premium(
        self, access: TelegramBotAccess
    ) -> bool | None: ...


class ITelegramBots(Protocol):
    async def get(self, id: int) -> TelegramBotModel: ...

    async def list(
        self, query: TelegramBotPage
    ) -> PagedType[TelegramBotModel]: ...

    async def access(self, id: int) -> TelegramBotAccess: ...

    async def find_access(self, id: int) -> TelegramBotAccess | None: ...


class ITelegramBotHealth(Protocol):
    async def refresh(self, limit: int) -> int: ...


class ITelegramBotRecords(Protocol):
    async def get_by_id(self, id: int) -> TelegramBotModel | None: ...

    async def page(
        self, *, limit: int, offset: int
    ) -> PagedType[TelegramBotModel]: ...

    async def save(self, record: TelegramBotModel) -> TelegramBotModel: ...

    async def due(
        self, cutoff: datetime, *, limit: int
    ) -> Sequence[TelegramBotModel]: ...

    async def record_observations(
        self, results: Sequence[TelegramBotObservation]
    ) -> int: ...


class ITelegramCredentials(Protocol):
    def seal(self, token: Secret[str] | SecretStr) -> str: ...

    def open(self, ciphertext: str) -> SecretStr: ...
