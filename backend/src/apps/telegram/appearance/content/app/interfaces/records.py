from typing import Protocol

from src.apps.telegram.appearance.content.domain.dtos.records import (
    TelegramContentWrite,
)
from src.apps.telegram.appearance.content.domain.models.records import (
    TelegramContentModel,
)


class ITelegramContent(Protocol):
    async def find_current(
        self, bot_id: int
    ) -> TelegramContentModel | None: ...

    async def current(self, bot_id: int) -> TelegramContentModel: ...

    async def save(
        self, bot_id: int, data: TelegramContentWrite
    ) -> TelegramContentModel: ...


class ITelegramContentRecords(Protocol):
    async def find_current(
        self, bot_id: int
    ) -> TelegramContentModel | None: ...

    async def save(
        self, record: TelegramContentModel
    ) -> TelegramContentModel: ...
