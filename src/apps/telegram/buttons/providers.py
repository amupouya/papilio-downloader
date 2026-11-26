from dishka import Provider, Scope, provide

from src.apps.telegram.buttons.app.interfaces.records import (
    ITelegramButtonRecords,
    ITelegramButtons,
)
from src.apps.telegram.buttons.app.services.records import TelegramButtons
from src.apps.telegram.buttons.infra.pg.repositories.records import (
    TelegramButtonRepository,
)


class TelegramButtonsProvider(Provider):
    scope = Scope.REQUEST

    records = provide(
        TelegramButtonRepository, provides=ITelegramButtonRecords
    )
    buttons = provide(TelegramButtons, provides=ITelegramButtons)
