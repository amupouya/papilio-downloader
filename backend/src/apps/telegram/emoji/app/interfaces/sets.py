from typing import Protocol

from src.apps.telegram.bots.domain.results.accounts import TelegramBotAccess
from src.apps.telegram.emoji.domain.dtos.sets import EmojiAsset, EmojiSetCreate
from src.apps.telegram.emoji.domain.results.sets import EmojiPreview, EmojiSet


class ITelegramEmoji(Protocol):
    async def get_set(self, bot_id: int, name: str) -> EmojiSet: ...

    async def preview(
        self, bot_id: int, name: str, item: str
    ) -> EmojiPreview: ...

    async def create_set(self, bot_id: int, data: EmojiSetCreate) -> str: ...

    async def add(self, bot_id: int, name: str, asset: EmojiAsset) -> None: ...


class ITelegramEmojiGateway(Protocol):
    async def get_set(
        self, access: TelegramBotAccess, name: str
    ) -> EmojiSet: ...

    async def preview(
        self, access: TelegramBotAccess, name: str, item: str
    ) -> EmojiPreview: ...

    async def create_set(
        self, access: TelegramBotAccess, data: EmojiSetCreate, owner_id: int
    ) -> bool: ...

    async def add(
        self,
        access: TelegramBotAccess,
        name: str,
        asset: EmojiAsset,
        owner_id: int,
    ) -> bool: ...
