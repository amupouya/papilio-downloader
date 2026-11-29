from papilio.schemas.outputs import BaseOutput

from src.apps.telegram.appearance.emoji.domain.results.sets import (
    EmojiMediaFormat,
)


class StandardEmojiOutput(BaseOutput):
    choices: tuple[str, ...]


class EmojiSetItemOutput(BaseOutput):
    id: str
    emoji: str | None
    custom_emoji_id: str | None
    preview_available: bool
    format: EmojiMediaFormat


class EmojiSetOutput(BaseOutput):
    name: str
    title: str
    kind: str
    items: tuple[EmojiSetItemOutput, ...]
