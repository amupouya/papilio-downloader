from typing import Protocol

from src.apps.telegram.appearance.content.domain.dtos.records import (
    TelegramContentWrite,
)
from src.apps.telegram.appearance.content.domain.models.records import (
    TelegramContentModel,
)

from ...domain.dtos.snapshots import TelegramContentSnapshot


class ITelegramContentQuery(Protocol):
    async def find_current(
        self, bot_id: int
    ) -> TelegramContentSnapshot | None: ...

    async def current(self, bot_id: int) -> TelegramContentSnapshot: ...


class ITelegramContent(Protocol):
    async def save(
        self, bot_id: int, data: TelegramContentWrite
    ) -> TelegramContentModel: ...


class ITelegramContentRecords(Protocol):
    async def find_welcome(self) -> dict[str, str] | None: ...

    async def find_current(
        self, bot_id: int
    ) -> TelegramContentModel | None: ...

    async def save(
        self, record: TelegramContentModel
    ) -> TelegramContentModel: ...
