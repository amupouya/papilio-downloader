from aiogram.enums import ButtonStyle
from papilio.schemas.outputs import BaseOutput


class TelegramButtonOutput(BaseOutput):
    key: str
    bot_id: int
    style: ButtonStyle | None
    emoji: str | None
    custom_emoji_id: str | None


class TelegramButtonAppearanceOutput(BaseOutput):
    style: ButtonStyle | None
    emoji: str | None
    icon_custom_emoji_id: str | None
