from collections.abc import Mapping
from dataclasses import dataclass

from src.apps.telegram.appearance.buttons.domain.enums.style import ButtonStyle


@dataclass(frozen=True, slots=True)
class TelegramButtonAppearance:
    style: ButtonStyle | None = None
    emoji: str | None = None
    icon_custom_emoji_id: str | None = None


type ButtonAppearances = Mapping[str, TelegramButtonAppearance]
