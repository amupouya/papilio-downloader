"""Shared native Telegram SDK resources."""

from collections.abc import AsyncIterator

from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.session.base import BaseSession
from dishka import Provider, Scope, provide


class MessengerProvider(Provider):
    scope = Scope.APP

    @provide
    async def telegram_session(self) -> AsyncIterator[BaseSession]:
        """Own the shared aiogram session for the application lifetime.

        Yields:
            A native session that opens its pool lazily.
        """
        session = AiohttpSession()
        try:
            yield session
        finally:
            await session.close()
