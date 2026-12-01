from dataclasses import dataclass

from .types import SetKind


@dataclass(frozen=True, slots=True)
class EmojiAsset:
    data: bytes
    filename: str
    fallback: str


@dataclass(frozen=True, slots=True)
class EmojiSetCreate:
    name: str
    title: str
    kind: SetKind
    asset: EmojiAsset
