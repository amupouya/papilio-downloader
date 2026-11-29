from typing import Protocol

from src.apps.telegram.appearance.emoji.domain.dtos.sets import (
    EmojiAsset,
    EmojiSetCreate,
)
from src.apps.telegram.appearance.emoji.domain.results.sets import (
    EmojiPreview,
    EmojiSet,
)
from src.apps.telegram.connections.bots.domain.results.accounts import (
    TelegramBotAccess,
)
from src.shared.messenger.changes import TelegramChangeStatus


class ITelegramEmoji(Protocol):
    async def get_set(self, bot_id: int, name: str) -> EmojiSet: ...

    async def preview(
        self, bot_id: int, name: str, item: str, *, motion: bool = False
    ) -> EmojiPreview: ...

    async def preview_custom(self, bot_id: int, id: str) -> EmojiPreview: ...


class ITelegramEmojiGateway(Protocol):
    async def get_set(
        self, access: TelegramBotAccess, name: str
    ) -> EmojiSet: ...

    async def preview(
        self,
        access: TelegramBotAccess,
        name: str,
        item: str,
        *,
        motion: bool = False,
    ) -> EmojiPreview: ...

    async def preview_custom(
        self, access: TelegramBotAccess, id: str
    ) -> EmojiPreview: ...

    async def create_set(
        self, access: TelegramBotAccess, data: EmojiSetCreate, owner_id: int
    ) -> TelegramChangeStatus: ...

    async def add(
        self,
        access: TelegramBotAccess,
        name: str,
        asset: EmojiAsset,
        owner_id: int,
    ) -> TelegramChangeStatus: ...
