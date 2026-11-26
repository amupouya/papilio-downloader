from aiogram import Bot, Dispatcher
from aiogram.client.session.base import BaseSession
from aiogram.types import Update
from dishka import AsyncContainer
from dishka.integrations.aiogram import CONTAINER_NAME

from src.apps.telegram.bots.domain.results.accounts import TelegramBotAccess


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
        update = Update.model_validate_json(payload, context={"bot": bot})
        await self.dispatcher.feed_update(
            bot,
            update,
            local_bot_id=bot_id,
            update_id=update.update_id,
            **{CONTAINER_NAME: self.container},
        )
