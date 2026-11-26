from dishka import Provider, Scope, provide

from src.apps.telegram_ui.updates.infra.aiogram.updates import TelegramUpdates


class TelegramUpdatesProvider(Provider):
    scope = Scope.REQUEST

    updates = provide(TelegramUpdates)
