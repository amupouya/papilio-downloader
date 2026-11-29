from aiogram import Bot, Dispatcher
from aiogram.client.session.base import BaseSession
from aiogram.exceptions import (
    ClientDecodeError,
    TelegramAPIError,
    TelegramForbiddenError,
)
from aiogram.types import Update
from dishka import AsyncContainer
from dishka.integrations.aiogram import CONTAINER_NAME
from pydantic import ValidationError

from src.apps.telegram.connections.bots.domain.results.accounts import (
    TelegramBotAccess,
)
from src.apps.telegram_ui.updates.domain.errors import TelegramUpdateError


class TelegramUpdates:
    def __init__(
        self,
        dispatcher: Dispatcher,
        session: BaseSession,
        container: AsyncContainer,
    ) -> None:
        self.dispatcher = dispatcher
        self.session = session
        self.container = container

    async def dispatch(
        self, bot_id: int, access: TelegramBotAccess, payload: bytes
    ) -> None:
        """Feed one authenticated update into the native router.

        Args:
            bot_id: Internal bot identity selected by the authenticated route.
            access: Snapshot of that bot's verified credential.
            payload: Bounded provider JSON.
        Returns:
            None after the selected native handler completes.
        """
        bot = Bot(access.token.get_secret_value(), session=self.session)
        try:
            update = Update.model_validate_json(payload, context={"bot": bot})
        except ValidationError:
            raise TelegramUpdateError(
                message="Invalid Telegram update",
                message_code="telegram_update_invalid",
                status_code=422,
            ) from None
        try:
            await self.dispatcher.feed_update(
                bot,
                update,
                local_bot_id=bot_id,
                update_id=update.update_id,
                **{CONTAINER_NAME: self.container},
            )
        except TelegramForbiddenError:
            # Telegram definitively refused the reply.
            pass
        except (ClientDecodeError, TelegramAPIError):
            raise TelegramUpdateError(
                message="Telegram response could not be confirmed",
                message_code="telegram_update_unconfirmed",
                status_code=502,
            ) from None
