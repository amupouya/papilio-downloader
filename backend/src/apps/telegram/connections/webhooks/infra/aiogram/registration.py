from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.methods import DeleteWebhook, SetWebhook

from src.apps.telegram.connections.bots.domain.results.accounts import (
    TelegramBotAccess,
)
from src.apps.telegram.connections.webhooks.domain.results.changes import (
    WebhookTarget,
)
from src.shared.messenger.changes import TelegramChangeStatus
from src.shared.messenger.mutations import TelegramMutation
from src.shared.messenger.webhooks import WebhookSecret


class TelegramWebhookGateway:
    def __init__(self, session: BaseSession) -> None:
        self.session = session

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
