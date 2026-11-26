from papilio.schemas.outputs import BaseOutput


class StandardEmojiOutput(BaseOutput):
    choices: tuple[str, ...]


class EmojiSetItemOutput(BaseOutput):
    id: str
    emoji: str | None
    custom_emoji_id: str | None
    preview_available: bool


class EmojiSetOutput(BaseOutput):
    name: str
    title: str
    kind: str
    items: tuple[EmojiSetItemOutput, ...]


class EmojiSetCreatedOutput(BaseOutput):
    name: str
