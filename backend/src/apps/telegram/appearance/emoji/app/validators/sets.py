from src.apps.telegram.appearance.emoji.domain.errors import TelegramEmojiError


class SetValidator:
    @staticmethod
    def require_owner(owner_id: int | None) -> int:
        """Require the configured owner before editing Telegram emoji sets."""
        if owner_id is None:
            raise TelegramEmojiError(
                message="Set a Telegram owner before editing emoji sets",
                message_code="telegram_emoji_owner_required",
                status_code=409,
            )
        return owner_id
