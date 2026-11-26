from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.exceptions import (
    ClientDecodeError,
    TelegramAPIError,
    TelegramNetworkError,
    TelegramServerError,
)
from aiogram.methods import DeleteWebhook, GetWebhookInfo, SetWebhook
from aiogram.methods.base import TelegramMethod

from src.apps.telegram.bots.domain.results.accounts import TelegramBotAccess
from src.apps.telegram.webhooks.domain.dtos.registration import (
    TelegramWebhookRegistration,
)
from src.apps.telegram.webhooks.domain.errors import TelegramWebhookError
from src.apps.telegram.webhooks.domain.results.observations import (
    TelegramWebhookObservation,
)
from src.apps.telegram.webhooks.infra.aiogram.mappers import WebhookMapper


class TelegramWebhookGateway:
    def __init__(self, session: BaseSession) -> None:
        self.session = session

    async def observe(
        self, access: TelegramBotAccess
    ) -> TelegramWebhookObservation:
        """Read the currently registered target and delivery diagnostics."""
        info = await self._request(access, GetWebhookInfo())
        return WebhookMapper.observation(info)

    async def register(
        self, access: TelegramBotAccess, data: TelegramWebhookRegistration
    ) -> bool:
        """Send native SetWebhook for the selected bot."""
        result = await self._request(
            access,
            SetWebhook(
                url=str(data.url),
                allowed_updates=sorted(
                    update.value for update in data.allowed_updates
                ),
                secret_token=data.secret_token.get_secret_value(),
                drop_pending_updates=False,
            ),
        )
        return result

    async def remove(self, access: TelegramBotAccess) -> bool:
        """Send native DeleteWebhook for the selected bot."""
        result = await self._request(
            access, DeleteWebhook(drop_pending_updates=False)
        )
        return result

    async def _request[T](
        self, access: TelegramBotAccess, operation: TelegramMethod[T]
    ) -> T:
        bot = Bot(access.token.get_secret_value(), session=self.session)
        try:
            result = await bot(operation)
        except (ClientDecodeError, TelegramNetworkError, TelegramServerError):
            raise TelegramWebhookError(
                message="Telegram webhook outcome is unconfirmed",
                message_code="telegram_webhook_unconfirmed",
                status_code=502,
            ) from None
        except TelegramAPIError:
            raise TelegramWebhookError(
                message="Telegram rejected the webhook operation",
                message_code="telegram_webhook_rejected",
                status_code=502,
            ) from None
        return result
