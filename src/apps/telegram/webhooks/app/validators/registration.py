from src.apps.telegram.webhooks.domain.errors import TelegramWebhookError


def require_accepted(accepted: bool) -> None:
    """Reject a webhook edit that Telegram did not accept."""
    if not accepted:
        raise TelegramWebhookError(
            message="Telegram rejected the webhook operation",
            message_code="telegram_webhook_rejected",
            status_code=502,
        )
