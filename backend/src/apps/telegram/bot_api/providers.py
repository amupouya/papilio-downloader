from dishka import Provider, Scope, provide

from src.apps.telegram.bot_api.app.interfaces.cache import IBotAPISettingsCache
from src.apps.telegram.bot_api.app.interfaces.credentials import (
    IBotAPISettings,
    IBotAPISettingsQuery,
    IBotAPISettingsRecords,
)
from src.apps.telegram.bot_api.app.queries.credentials import (
    BotAPISettingsQuery,
)
from src.apps.telegram.bot_api.app.services.credentials import BotAPISettings
from src.apps.telegram.bot_api.infra.pg.repositories.credentials import (
    BotAPISettingsRepository,
)
from src.apps.telegram.bot_api.infra.redis.repositories.credentials import (
    BotAPISettingsCache,
)


class BotAPISettingsProvider(Provider):
    scope = Scope.REQUEST

    records = provide(
        BotAPISettingsRepository, provides=IBotAPISettingsRecords
    )
    settings = provide(BotAPISettings, provides=IBotAPISettings)
    query = provide(BotAPISettingsQuery, provides=IBotAPISettingsQuery)
    cache = provide(
        BotAPISettingsCache, provides=IBotAPISettingsCache, scope=Scope.APP
    )
