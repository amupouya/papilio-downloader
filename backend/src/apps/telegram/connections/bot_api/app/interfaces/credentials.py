from typing import Protocol

from src.apps.telegram.connections.bot_api.domain.dtos.credentials import (
    BotAPIWrite,
)
from src.apps.telegram.connections.bot_api.domain.models.bot_api import (
    BotAPICredentials,
)
from src.apps.telegram.connections.bot_api.domain.models.db import (
    BotAPISettingsModel,
)


class IBotAPISettingsReaderService(Protocol):
    async def api_id(self) -> int | None: ...


class IBotAPISettings(Protocol):
    async def save(self, data: BotAPIWrite) -> int: ...

    async def credentials(self) -> BotAPICredentials: ...


class IBotAPISettingsRecords(Protocol):
    async def api_id(self) -> int | None: ...

    async def current(self) -> BotAPISettingsModel | None: ...

    async def save(
        self, record: BotAPISettingsModel
    ) -> BotAPISettingsModel: ...
