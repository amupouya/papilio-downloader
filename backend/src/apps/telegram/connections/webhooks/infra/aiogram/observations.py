from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.exceptions import (
    ClientDecodeError,
    TelegramAPIError,
    TelegramNetworkError,
    TelegramServerError,
)
from aiogram.methods import GetWebhookInfo
from aiogram.utils.token import TokenValidationError

from src.apps.telegram.connections.bots.domain.models.accounts import (
    TelegramBotAccess,
)
from src.apps.telegram.connections.webhooks.domain.enums.observation import (
    WebhookObservationFailure,
)
from src.apps.telegram.connections.webhooks.domain.models.observations import (
    WebhookObservationResult,
)
from src.apps.telegram.connections.webhooks.infra.aiogram.mappers import (
    WebhookMapper,
)


class TelegramWebhookReader:
    timeout_seconds = 10

    def __init__(self, session: BaseSession) -> None:
        self.session = session

    async def observe(
        self, access: TelegramBotAccess
    ) -> WebhookObservationResult:
        """Adapt one Telegram webhook status request without retrying it.

        Args:
            access: Borrowed bot credential for the native SDK call.
        Returns:
            Provider diagnostics or a safe failure category. An empty callback
            is only reported when Telegram confirms it.
        Raises:
            CancelledError: Cancellation propagates outside the result.
        """
        try:
            bot = Bot(access.token.get_secret_value(), session=self.session)
            info = await bot(
                GetWebhookInfo(), request_timeout=self.timeout_seconds
            )
        except (
            ClientDecodeError,
            TelegramNetworkError,
            TelegramServerError,
            TimeoutError,
        ):
            result: WebhookObservationResult = (
                WebhookObservationFailure.UNCONFIRMED
            )
        except (TelegramAPIError, TokenValidationError):
            result = WebhookObservationFailure.REJECTED
        else:
            result = WebhookMapper.observation(info)
        return result
