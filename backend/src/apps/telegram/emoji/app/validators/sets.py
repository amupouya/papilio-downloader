from src.apps.telegram.emoji.domain.errors import TelegramEmojiError


def require_owner(owner_id: int | None) -> int:
    """Require the configured owner before editing Telegram emoji sets."""
    if owner_id is None:
        raise TelegramEmojiError(
            message="Set a Telegram owner before editing emoji sets",
            message_code="telegram_emoji_owner_required",
            status_code=409,
        )
    return owner_id


def require_accepted(accepted: bool) -> None:
    """Reject a remote edit that Telegram did not accept."""
    if not accepted:
        raise TelegramEmojiError(
            message="Telegram rejected the emoji set operation",
            message_code="telegram_emoji_rejected",
            status_code=502,
        )
