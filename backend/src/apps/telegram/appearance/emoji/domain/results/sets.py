from dataclasses import dataclass
from typing import Literal

type EmojiMediaFormat = Literal["static", "tgs", "webm"]


@dataclass(frozen=True, slots=True)
class EmojiSetItem:
    id: str
    emoji: str | None
    custom_emoji_id: str | None
    preview_available: bool
    format: EmojiMediaFormat


@dataclass(frozen=True, slots=True)
class EmojiSet:
    name: str
    title: str
    kind: str
    items: tuple[EmojiSetItem, ...]


@dataclass(frozen=True, slots=True)
class EmojiPreview:
    data: bytes
    media_type: str
