from collections.abc import Awaitable, Callable

from papilio.core import resources
from papilio.errors.exceptions import ForbiddenException

from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramBots,
)
from src.apps.telegram_ui.updates.app.interfaces.inbox import ITelegramUpdates
from src.shared.messenger.webhooks import WebhookSecret


class TelegramInbox:
    def __init__(self, bots: ITelegramBots, updates: ITelegramUpdates) -> None:
        self.bots = bots
        self.updates = updates

    async def receive(
        self,
        bot_id: int,
        secret: str | None,
        read_body: Callable[[], Awaitable[bytes]],
    ) -> None:
        """Authenticate the selected bot before reading its Telegram delivery.

        Args:
            bot_id: Local recipient addressed by Telegram.
            secret: Telegram authentication header.
            read_body: Deferred, bounded body read owned by the transport.
        Returns:
            None after dispatch or a provider-confirmed non-deliverable reply.
        Raises:
            ForbiddenException: The selected bot or secret is invalid.
            TelegramUpdateError: The payload or provider response is invalid.
        """
        access = (
            await self.bots.find_access(bot_id) if secret is not None else None
        )
        if (
            access is None
            or secret is None
            or not WebhookSecret.matches(
                access.token.get_secret_value(), secret
            )
        ):
            raise ForbiddenException(
                "Invalid webhook secret", resources.INVALID_TOKEN
            )
        payload = await read_body()
        await self.updates.dispatch(bot_id, access, payload)
