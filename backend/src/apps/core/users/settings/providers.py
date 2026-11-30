from dishka import Provider, Scope, provide
from papilio.infra.redis.client import RedisClient

from src.shared.cache.redis import RedisRecordCache

from .app.interfaces.cache import IUserSettingsCache
from .app.interfaces.records import (
    IUserSettings,
    IUserSettingsQuery,
    IUserSettingsRecords,
)
from .app.queries.records import UserSettingsQuery
from .app.services.records import UserSettings
from .domain.models.records import UserSettingsModel
from .infra.pg.repositories.records import UserSettingsRepository


class UserSettingsProvider(Provider):
    scope = Scope.REQUEST

    records = provide(UserSettingsRepository, provides=IUserSettingsRecords)
    query = provide(UserSettingsQuery, provides=IUserSettingsQuery)
    settings = provide(UserSettings, provides=IUserSettings)

    @provide(scope=Scope.APP)
    def cache(self, redis: RedisClient | None) -> IUserSettingsCache:
        return RedisRecordCache(
            redis, "downloader:users:settings:v1:", UserSettingsModel
        )
