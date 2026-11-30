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
