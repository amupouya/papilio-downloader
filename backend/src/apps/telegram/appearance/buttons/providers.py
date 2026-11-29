from dishka import Provider, Scope, provide

from src.apps.telegram.appearance.buttons.app.interfaces.records import (
    ITelegramButtonRecords,
    ITelegramButtons,
)
from src.apps.telegram.appearance.buttons.app.services.records import (
    TelegramButtons,
)

from .infra.pg.repositories.records import (
    TelegramButtonRepository,
)


class TelegramButtonsProvider(Provider):
    scope = Scope.REQUEST

    records = provide(
        TelegramButtonRepository, provides=ITelegramButtonRecords
    )
    buttons = provide(TelegramButtons, provides=ITelegramButtons)
