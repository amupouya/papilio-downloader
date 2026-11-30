from typing import Protocol

from src.apps.telegram.appearance.buttons.domain.dtos.records import (
    TelegramButtonWrite,
)
from src.apps.telegram.appearance.buttons.domain.models.records import (
    TelegramButtonModel,
)
from src.apps.telegram.appearance.buttons.domain.results.appearance import (
    TelegramButtonAppearance,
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
