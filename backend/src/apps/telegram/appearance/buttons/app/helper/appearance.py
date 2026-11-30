"""Resolve effective appearances from stored and default button data."""

from src.apps.telegram.appearance.buttons.domain.dtos.write import (
    TelegramButtonWrite,
)
from src.apps.telegram.appearance.buttons.domain.models.appearance import (
    TelegramButtonAppearance,
)
from src.apps.telegram.appearance.buttons.domain.models.db import (
    TelegramButtonModel,
)


class ButtonPresentation:
    @staticmethod
    def for_account(
        record: TelegramButtonModel,
        *,
        premium: bool | None,
        connected: bool | None,
    ) -> TelegramButtonAppearance:
        icon = (
            record.custom_emoji_id
            if premium is True and connected is True
            else None
        )
        return TelegramButtonAppearance(
            record.style, record.emoji if icon is None else None, icon
        )

    @staticmethod
    def effective(
        default: TelegramButtonWrite | None,
        override: TelegramButtonAppearance | None,
    ) -> TelegramButtonAppearance:
        if override is None:
            result = (
                TelegramButtonAppearance(default.style, default.emoji)
                if default is not None
                else TelegramButtonAppearance()
            )
        else:
            result = TelegramButtonAppearance(
                override.style,
                override.emoji
                or (default.emoji if default is not None else None),
                override.icon_custom_emoji_id,
            )
        return result
