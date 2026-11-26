from dataclasses import dataclass
from typing import Annotated, Literal

from aiogram.enums import StickerType
from pydantic import Field

type SetName = Annotated[str, Field(pattern=r"^[A-Za-z][A-Za-z0-9_]{0,63}$")]
type SetTitle = Annotated[str, Field(min_length=1, max_length=64)]
type EmojiLabel = Annotated[str, Field(min_length=1, max_length=16)]
type SetKind = Literal[StickerType.REGULAR, StickerType.CUSTOM_EMOJI]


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
