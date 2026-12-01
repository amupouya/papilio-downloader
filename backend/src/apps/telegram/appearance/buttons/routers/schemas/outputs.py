from papilio.schemas.outputs import BaseOutput

from src.apps.telegram.appearance.buttons.domain.enums.keys import (
    ButtonGroup,
    ButtonKey,
)
from src.apps.telegram.appearance.buttons.domain.enums.style import ButtonStyle


class TelegramButtonSpecOutput(BaseOutput):
    key: ButtonKey
    group: ButtonGroup
    default_emoji: str
    default_style: ButtonStyle | None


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
