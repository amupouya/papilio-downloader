from collections.abc import Mapping
from dataclasses import dataclass

from aiogram.enums import ButtonStyle


@dataclass(frozen=True, slots=True)
class TelegramButtonAppearance:
    style: ButtonStyle | None = None
    emoji: str | None = None
    icon_custom_emoji_id: str | None = None


type ButtonAppearances = Mapping[str, TelegramButtonAppearance]
