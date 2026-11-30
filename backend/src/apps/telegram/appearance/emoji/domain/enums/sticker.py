"""Telegram sticker types used in stored appearance changes."""

from enum import StrEnum


class StickerType(StrEnum):
    REGULAR = "regular"
    MASK = "mask"
    CUSTOM_EMOJI = "custom_emoji"
