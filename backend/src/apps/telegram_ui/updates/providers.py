from dishka import Provider, Scope, provide

from src.apps.telegram_ui.updates.app.interfaces.inbox import (
    ITelegramInbox,
    ITelegramUpdates,
)
from src.apps.telegram_ui.updates.app.services.inbox import TelegramInbox
from src.apps.telegram_ui.updates.infra.aiogram.updates import TelegramUpdates


class TelegramUpdatesProvider(Provider):
    scope = Scope.REQUEST

    updates = provide(TelegramUpdates, provides=ITelegramUpdates)
    inbox = provide(TelegramInbox, provides=ITelegramInbox)
