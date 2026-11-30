from datetime import timedelta

from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.exceptions import (
    ClientDecodeError,
    TelegramAPIError,
    TelegramBadRequest,
    TelegramForbiddenError,
    TelegramNotFound,
    TelegramRetryAfter,
)
from papilio.utils.dates import utc_now

from src.apps.telegram.connections.bots.domain.models.accounts import (
    TelegramBotAccess,
)
from src.apps.telegram_ui.deliveries.domain.models.events import (
    TelegramMessageExpiry,
)


class TelegramMessageRemoval:
    deletion_window = timedelta(hours=48)
    request_timeout = 5
    retry_delay = 30

    def __init__(self, session: BaseSession) -> None:
        self.session = session

    async def delete(
        self, expiry: TelegramMessageExpiry, access: TelegramBotAccess
    ) -> int | None:
        """Delete the exact outgoing message from the provider conversation.

        Args:
            expiry: Only the message previously confirmed by Telegram.
            access: Fresh credentials for its original registered bot.
        Returns:
            Retry delay in seconds for a transient failure or None when done
            or no longer deletable. A missing message may be manually deleted.
        """
        retry_after = None
        if utc_now() - expiry.sent_at < self.deletion_window:
            bot = Bot(access.token.get_secret_value(), session=self.session)
            try:
                await bot.delete_message(
                    chat_id=expiry.chat_id,
                    message_id=expiry.message_id,
                    request_timeout=self.request_timeout,
                )
            except TelegramRetryAfter as error:
                retry_after = error.retry_after
            except (
                TelegramBadRequest,
                TelegramForbiddenError,
                TelegramNotFound,
            ):
                pass
            except (TelegramAPIError, ClientDecodeError):
                retry_after = self.retry_delay
        return retry_after
