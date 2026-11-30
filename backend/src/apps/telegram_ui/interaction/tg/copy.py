from collections.abc import Mapping

from src.apps.telegram.appearance.buttons.domain.enums.keys import ButtonKey
from src.apps.telegram_ui.interaction.domain.enums.copy import CopyKey
from src.apps.telegram_ui.interaction.domain.models.appearance import (
    BotAppearance,
)


class BotCopy:
    @staticmethod
    def text(
        appearance: BotAppearance,
        key: CopyKey,
        *,
        variables: Mapping[str, str] | None = None,
    ) -> str:
        """Insert only variables supplied by the rendering operation."""
        value = appearance.texts.get(key, "")
        if variables:
            for name, replacement in variables.items():
                value = value.replace("{" + name + "}", replacement)
        return value

    @staticmethod
    def label(appearance: BotAppearance, key: ButtonKey, fallback: str) -> str:
        """Read a plain button label with its native fallback."""
        return appearance.texts.get(f"button_{key.value}") or fallback
