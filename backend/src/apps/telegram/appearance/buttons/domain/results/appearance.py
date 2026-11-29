from collections.abc import Mapping
from dataclasses import dataclass

from aiogram.enums import ButtonStyle

from src.apps.telegram.appearance.buttons.domain.models.records import (
    TelegramButtonModel,
)


@dataclass(frozen=True, slots=True)
class TelegramButtonAppearance:
    style: ButtonStyle | None = None
    emoji: str | None = None
    icon_custom_emoji_id: str | None = None

    @classmethod
    def for_account(
        cls,
        record: TelegramButtonModel,
        *,
        premium: bool | None,
        connected: bool | None,
    ) -> "TelegramButtonAppearance":
        icon = (
            record.custom_emoji_id
            if premium is True and connected is True
            else None
        )
        return cls(record.style, record.emoji if icon is None else None, icon)


type ButtonAppearances = Mapping[str, TelegramButtonAppearance]
