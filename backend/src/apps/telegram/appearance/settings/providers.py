from dishka import Provider, Scope, provide

from src.apps.telegram.appearance.settings.app.interfaces.records import (
    ITelegramSettingRecords,
    ITelegramSettings,
)
from src.apps.telegram.appearance.settings.app.services.records import (
    TelegramSettings,
)

from .infra.pg.repositories.records import (
    TelegramSettingRepository,
)


class TelegramSettingsProvider(Provider):
    scope = Scope.REQUEST

    records = provide(
        TelegramSettingRepository, provides=ITelegramSettingRecords
    )
    settings = provide(TelegramSettings, provides=ITelegramSettings)
