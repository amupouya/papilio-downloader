from pathlib import Path

from papilio.schemas.inputs import BaseDTO

from src.apps.telegram.appearance.buttons.domain.dtos.records import (
    TelegramButtonWrite,
)
from src.apps.telegram.appearance.buttons.domain.enums.keys import ButtonKey
from src.apps.telegram.appearance.content.domain.dtos.records import (
    BotText,
    BotTextKey,
)
from src.apps.telegram.appearance.content.domain.dtos.snapshots import (
    TelegramContentDefaults,
)
from src.apps.telegram.appearance.content.domain.locales import content_key
from src.shared.enums.locales import TelegramLocale


class WelcomeSeed(BaseDTO):
    welcome_markdown: BotText


class InteractionSeed(BaseDTO):
    texts: dict[BotTextKey, BotText]
    buttons: dict[ButtonKey, TelegramButtonWrite]


class PresentationSeed(BaseDTO):
    locales: dict[TelegramLocale, dict[BotTextKey, BotText]]
    buttons: dict[ButtonKey, TelegramButtonWrite]


def load_welcome() -> TelegramContentDefaults:
    path = Path(__file__).with_name("data") / "welcome.json"
    data = WelcomeSeed.model_validate_json(path.read_bytes())
    return TelegramContentDefaults(texts=data.model_dump())


def load_interaction() -> TelegramContentDefaults:
    path = Path(__file__).with_name("data") / "interaction.json"
    data = InteractionSeed.model_validate_json(path.read_bytes())
    return TelegramContentDefaults(texts=data.texts, buttons=data.buttons)


def load_localized(filename: str) -> TelegramContentDefaults:
    path = Path(__file__).with_name("data") / filename
    data = PresentationSeed.model_validate_json(path.read_bytes())
    texts = {
        content_key(locale, key): value
        for locale, messages in data.locales.items()
        for key, value in messages.items()
    }
    return TelegramContentDefaults(texts=texts, buttons=data.buttons)
