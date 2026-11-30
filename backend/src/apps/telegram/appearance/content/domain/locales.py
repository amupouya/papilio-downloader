from collections.abc import Mapping
from enum import StrEnum


class TelegramLocale(StrEnum):
    PERSIAN = "fa"
    ENGLISH = "en"
    RUSSIAN = "ru"
    CHINESE = "zh"

    @classmethod
    def choose(cls, language_code: str | None) -> "TelegramLocale":
        """Resolve Telegram's IETF language tag to a supported locale."""
        primary = (language_code or cls.PERSIAN).lower().partition("-")[0]
        try:
            locale = cls(primary)
        except ValueError:
            locale = cls.ENGLISH
        return locale

    def content_key(self, key: str) -> str:
        """Preserve the keys used by existing Persian content."""
        return key if self is self.PERSIAN else f"{self.value}_{key}"


message_topics = ("welcome", "help", "sources")
message_keys = frozenset(
    locale.content_key(topic)
    for locale in TelegramLocale
    for topic in message_topics
)


def merge_copy(
    defaults: Mapping[str, str], overrides: Mapping[str, str]
) -> dict[str, str]:
    """Overlay edited text and remove the baseline's alternate format."""
    result = dict(defaults)
    for key in overrides:
        if key in message_keys:
            result.pop(key + "_markdown", None)
        elif (plain := key.removesuffix("_markdown")) in message_keys:
            result.pop(plain, None)
    result.update(overrides)
    return result


def localized_copy(
    texts: Mapping[str, str], locale: TelegramLocale
) -> Mapping[str, str]:
    """Read translations with the existing copy as a fallback."""
    result = texts
    if locale is not TelegramLocale.PERSIAN:
        prefix = locale.value + "_"
        translations = {
            key.removeprefix(prefix): value
            for key, value in texts.items()
            if key.startswith(prefix)
        }
        result = merge_copy(texts, translations)
    return result
