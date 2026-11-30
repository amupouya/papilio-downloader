from collections.abc import Mapping
from dataclasses import dataclass, field

from src.apps.telegram.appearance.buttons.domain.models.appearance import (
    ButtonAppearances,
)
from src.shared.enums.locales import TelegramLocale


@dataclass(frozen=True, slots=True)
class BotAppearance:
    buttons: ButtonAppearances = field(default_factory=dict)
    texts: Mapping[str, str] = field(default_factory=dict)
    images: Mapping[str, str] = field(default_factory=dict)
    locale: TelegramLocale = TelegramLocale.PERSIAN
    inline_queries: bool = False
