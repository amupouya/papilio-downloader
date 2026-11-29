from datetime import datetime
from typing import Protocol

from src.apps.telegram.appearance.emoji.domain.dtos.sets import (
    EmojiAsset,
    EmojiSetCreate,
)
from src.apps.telegram.appearance.emoji.domain.models.changes import (
    TelegramEmojiChangeModel,
)
from src.apps.telegram.appearance.emoji.domain.results.changes import (
    EmojiChange,
    EmojiClaim,
)
from src.shared.messenger.changes import TelegramChangeStatus


class IEmojiChangeCommand(Protocol):
    async def create(
        self, bot_id: int, data: EmojiSetCreate
    ) -> TelegramEmojiChangeModel: ...

    async def add(
        self, bot_id: int, name: str, asset: EmojiAsset
    ) -> TelegramEmojiChangeModel: ...


class IEmojiChangeRepository(Protocol):
    async def create(
        self, data: TelegramEmojiChangeModel
    ) -> TelegramEmojiChangeModel: ...

    async def owned(self, bot_id: int, id: int) -> EmojiChange | None: ...

    async def get_by_id(self, id: int) -> TelegramEmojiChangeModel | None: ...

    async def claim(
        self,
        id: int,
        *,
        expected: TelegramChangeStatus,
        status: TelegramChangeStatus,
    ) -> TelegramEmojiChangeModel | None: ...

    async def finish(
        self,
        id: int,
        *,
        expected: TelegramChangeStatus,
        status: TelegramChangeStatus,
        stale_before: datetime | None = None,
    ) -> None: ...


class IEmojiChangeExecution(Protocol):
    async def claim(self, id: int) -> EmojiClaim: ...

    async def finish(self, id: int, status: TelegramChangeStatus) -> None: ...


class IEmojiChangePipeline(Protocol):
    async def apply(self, id: int) -> bool: ...
