from collections.abc import Mapping

from src.shared.enums.locales import TelegramLocale


def content_key(locale: TelegramLocale, key: str) -> str:
    """Preserve the keys used by existing Persian content."""
    return key if locale is TelegramLocale.PERSIAN else f"{locale.value}_{key}"


message_topics = ("welcome", "help", "sources")
message_keys = frozenset(
    content_key(locale, topic)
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
