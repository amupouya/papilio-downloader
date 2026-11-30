from datetime import datetime

from dishka import AsyncContainer
from papilio.core.logger import logger
from papilio.infra.db.tools.decorators import transactional
from papilio.infra.scopes import Inject, request_scoped
from papilio_tasks.apps.outbox import OutboxWriter
from sqlalchemy.exc import DBAPIError, TimeoutError

from src.apps.telegram_ui.deliveries.domain.models.events import (
    TelegramMessageExpiry,
)
from src.apps.telegram_ui.deliveries.infra.broker.publishers import (
    file_expired,
)


class TelegramExpiryTimer:
    def __init__(self, container: AsyncContainer) -> None:
        self.container = container

    @request_scoped
    async def schedule(
        self,
        expiry: TelegramMessageExpiry,
        at: datetime,
        *,
        writer: OutboxWriter = Inject(),
    ) -> None:
        """Persist the native activation time for one confirmed message.

        Args:
            expiry: Identity and send time returned by Telegram.
            at: Earliest UTC time the message may be removed.
            writer: Native outbox handle in this independent request scope.
        """
        try:
            await self._schedule(expiry, at, writer)
        except (DBAPIError, TimeoutError):
            logger.warning("Could not persist the Telegram file expiry timer")

    @transactional
    async def _schedule(
        self, expiry: TelegramMessageExpiry, at: datetime, writer: OutboxWriter
    ) -> None:
        await writer.runtime.native.publish(
            {"event": expiry, "options": {}},
            queue=writer.runtime.key(file_expired),
            session=writer.session,
            activate_at=at,
            timer_id=f"{expiry.bot_id}:{expiry.chat_id}:{expiry.message_id}",
        )
