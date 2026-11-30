from collections.abc import Mapping
from dataclasses import dataclass

from aiogram.enums import ButtonStyle

from src.apps.telegram.appearance.buttons.domain.dtos.records import (
    TelegramButtonWrite,
)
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

    @classmethod
    def effective(
        cls,
        default: TelegramButtonWrite | None,
        override: "TelegramButtonAppearance | None",
    ) -> "TelegramButtonAppearance":
        if override is None:
            result = (
                cls(default.style, default.emoji)
                if default is not None
                else cls()
            )
        else:
            result = cls(
                override.style,
                override.emoji
                or (default.emoji if default is not None else None),
                override.icon_custom_emoji_id,
            )
        return result


type ButtonAppearances = Mapping[str, TelegramButtonAppearance]
