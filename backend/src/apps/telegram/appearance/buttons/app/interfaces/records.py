from typing import Protocol

from src.apps.telegram.appearance.buttons.domain.dtos.write import (
    TelegramButtonWrite,
)
from src.apps.telegram.appearance.buttons.domain.models.appearance import (
    TelegramButtonAppearance,
)
from src.apps.telegram.appearance.buttons.domain.models.db import (
    TelegramButtonModel,
)


class ITelegramButtons(Protocol):
    async def save(
        self, bot_id: int, key: str, data: TelegramButtonWrite
    ) -> TelegramButtonModel: ...


class ITelegramButtonReaderService(Protocol):
    async def current(self, bot_id: int, key: str) -> TelegramButtonModel: ...

    async def appearances(
        self, bot_id: int
    ) -> dict[str, TelegramButtonAppearance]: ...

    async def appearance(
        self, bot_id: int, key: str
    ) -> TelegramButtonAppearance: ...

    async def find_appearance(
        self, bot_id: int, key: str
    ) -> TelegramButtonAppearance | None: ...


class ITelegramButtonRecords(Protocol):
    async def list(self, bot_id: int) -> tuple[TelegramButtonModel, ...]: ...

    async def find(
        self, bot_id: int, key: str
    ) -> TelegramButtonModel | None: ...

    async def save(
        self, record: TelegramButtonModel
    ) -> TelegramButtonModel: ...
