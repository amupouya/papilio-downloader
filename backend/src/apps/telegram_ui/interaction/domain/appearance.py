from collections.abc import Mapping
from dataclasses import dataclass, field

from src.apps.telegram.appearance.buttons.domain.enums.keys import ButtonKey
from src.apps.telegram.appearance.buttons.domain.results.appearance import (
    ButtonAppearances,
)
from src.shared.enums.locales import TelegramLocale

from .copy import CopyKey


@dataclass(frozen=True, slots=True)
class BotAppearance:
    buttons: ButtonAppearances = field(default_factory=dict)
    texts: Mapping[str, str] = field(default_factory=dict)
    images: Mapping[str, str] = field(default_factory=dict)
    locale: TelegramLocale = TelegramLocale.PERSIAN
    inline_queries: bool = False

    def text(
        self, key: CopyKey, *, variables: Mapping[str, str] | None = None
    ) -> str:
        """Insert only variables supplied by the rendering operation."""
        value = self.texts.get(key, "")
        if variables:
            for name, replacement in variables.items():
                value = value.replace("{" + name + "}", replacement)
        return value

    def label(self, key: ButtonKey, fallback: str) -> str:
        """Read a plain button label with its native fallback."""
        return self.texts.get(f"button_{key.value}") or fallback
