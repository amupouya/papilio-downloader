from dishka import Provider, Scope, provide

from src.apps.telegram.connections.bot_api.app.interfaces.cache import (
    IBotAPISettingsCache,
)
from src.apps.telegram.connections.bot_api.app.interfaces.credentials import (
    IBotAPISettings,
    IBotAPISettingsReaderService,
    IBotAPISettingsRecords,
)
from src.apps.telegram.connections.bot_api.app.services.credentials import (
    BotAPISettings,
)

from .app.services.credentials_reader import BotAPISettingsReaderService
from .infra.pg.repositories.credentials import (
    BotAPISettingsRepository,
)
from .infra.redis.store import (
    BotAPISettingsCache,
)


class BotAPISettingsProvider(Provider):
    scope = Scope.REQUEST

    records = provide(
        BotAPISettingsRepository, provides=IBotAPISettingsRecords
    )
    settings = provide(BotAPISettings, provides=IBotAPISettings)
    query = provide(
        BotAPISettingsReaderService, provides=IBotAPISettingsReaderService
    )
    cache = provide(
        BotAPISettingsCache, provides=IBotAPISettingsCache, scope=Scope.APP
    )
