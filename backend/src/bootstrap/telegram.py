"""Compose native aiogram routers from enabled applications."""

from collections.abc import AsyncIterator, Sequence

from aiogram import Dispatcher, Router
from dishka import Provider, Scope, provide
from papilio_tasks.tools.bootstrap import Bootstrapper


class TelegramDispatcherProvider(Provider):
    def __init__(self, modules: Sequence[str]) -> None:
        """Retain the module roots enabled for this application.

        Args:
            modules: Python packages selected by the native settings.
        """
        super().__init__()
        self.modules = tuple(modules)

    @provide(scope=Scope.APP)
    async def dispatcher(self) -> AsyncIterator[Dispatcher]:
        """Compose freshly discovered routers and run their lifecycle hooks.

        Yields:
            The application-scoped aiogram dispatcher.
        """
        dispatcher = Dispatcher()
        for router in Bootstrapper(self.modules).classes("tg", Router):
            dispatcher.include_router(router())
        try:
            await dispatcher.emit_startup()
            yield dispatcher
        finally:
            await dispatcher.emit_shutdown()
