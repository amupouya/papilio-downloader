"""Shared native Telegram SDK resources."""

from collections.abc import AsyncGenerator

from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.session.base import BaseSession
from aiogram.client.telegram import PRODUCTION, TelegramAPIServer
from dishka import Provider, Scope, provide

from src.settings.config import TelegramAPIConfig


class MessengerProvider(Provider):
    scope = Scope.APP

    def __init__(self, config: TelegramAPIConfig) -> None:
        super().__init__()
        self.config = config

    @provide
    def settings(self) -> TelegramAPIConfig:
        """Expose the Bot API settings selected for this process."""
        return self.config

    @provide
    async def telegram_session(
        self, config: TelegramAPIConfig
    ) -> AsyncGenerator[BaseSession]:
        """Own the shared aiogram session for the application lifetime.

        Yields:
            A native session that opens its pool lazily.
        """
        api = (
            TelegramAPIServer.from_base(str(config.local_url), is_local=True)
            if config.local_url is not None
            else PRODUCTION
        )
        session = AiohttpSession(api=api)
        try:
            yield session
        finally:
            await session.close()
