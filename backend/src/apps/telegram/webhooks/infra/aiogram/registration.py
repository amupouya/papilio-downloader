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
from src.apps.telegram.webhooks.domain.errors import TelegramWebhookError
from src.apps.telegram.webhooks.domain.results.changes import WebhookTarget
from src.apps.telegram.webhooks.domain.results.observations import (
    TelegramWebhookObservation,
)
from src.apps.telegram.webhooks.infra.aiogram.mappers import WebhookMapper
from src.shared.messenger.changes import TelegramChangeStatus
from src.shared.messenger.mutations import TelegramMutation
from src.shared.messenger.webhooks import WebhookSecret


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
        self, access: TelegramBotAccess, target: WebhookTarget
    ) -> TelegramChangeStatus:
        """Set the desired callback while preserving pending Telegram updates.

        Args:
            access: Confirmed bot credential.
            target: Callback, update types and optional operator secret.
        Returns:
            The response classification for this operation.
        """
        secret = (
            WebhookSecret.derive(access.token.get_secret_value())
            if target.secret is None
            else target.secret.get_secret_value()
        )
        result = await TelegramMutation.apply(
            Bot(access.token.get_secret_value(), session=self.session),
            SetWebhook(
                url=target.url,
                allowed_updates=list(target.allowed_updates),
                secret_token=secret,
                drop_pending_updates=False,
            ),
        )
        return result

    async def remove(self, access: TelegramBotAccess) -> TelegramChangeStatus:
        """Remove the callback while preserving pending Telegram updates.

        Args:
            access: Confirmed bot credential.
        Returns:
            The response classification for this operation.
        """
        result = await TelegramMutation.apply(
            Bot(access.token.get_secret_value(), session=self.session),
            DeleteWebhook(drop_pending_updates=False),
        )
        return result

    async def _request[T](
        self, access: TelegramBotAccess, operation: TelegramMethod[T]
    ) -> T:
        bot = Bot(access.token.get_secret_value(), session=self.session)
        try:
            result = await bot(operation, request_timeout=10)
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
