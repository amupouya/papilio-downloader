from urllib.parse import urlsplit

from aiogram.types import WebhookInfo

from src.apps.telegram.connections.webhooks.domain.models.observations import (
    TelegramWebhookObservation,
)


class WebhookMapper:
    @staticmethod
    def observation(info: WebhookInfo) -> TelegramWebhookObservation:
        """Materialize safe current facts from Telegram's observation.

        Args:
            info: Native Bot API result, including potentially private fields.
        Returns:
            Delivery counters and the registered hostname.
        """
        return TelegramWebhookObservation(
            registered=bool(info.url),
            host=urlsplit(info.url).hostname if info.url else None,
            pending_updates=info.pending_update_count,
            allowed_updates=(
                tuple(info.allowed_updates)
                if info.allowed_updates is not None
                else None
            ),
            max_connections=info.max_connections,
            last_error_at=info.last_error_date,
        )
