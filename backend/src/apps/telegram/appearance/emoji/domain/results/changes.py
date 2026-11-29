from dataclasses import dataclass

from src.apps.telegram.appearance.emoji.domain.dtos.sets import (
    EmojiAsset,
    EmojiSetCreate,
)
from src.apps.telegram.connections.bots.domain.results.accounts import (
    TelegramBotAccess,
)
from src.shared.messenger.changes import TelegramChangeStatus


@dataclass(frozen=True, slots=True)
class EmojiChange:
    id: int
    name: str
    status: TelegramChangeStatus


@dataclass(frozen=True, slots=True)
class EmojiWork:
    access: TelegramBotAccess
    owner_id: int
    name: str
    asset: EmojiAsset
    new_set: EmojiSetCreate | None


@dataclass(frozen=True, slots=True)
class EmojiClaim:
    work: EmojiWork | None = None
    retry_later: bool = False
