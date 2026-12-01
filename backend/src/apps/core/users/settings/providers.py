from dishka import Provider, Scope, provide
from papilio.infra.redis.client import RedisClient

from src.apps.core.users.settings.domain.models.db import UserSettingsModel
from src.shared.infra.redis.store import RedisRecordCache

from .app.interfaces.cache import IUserSettingsCache
from .app.interfaces.settings import (
    IUserSettings,
    IUserSettingsReaderService,
    IUserSettingsRecords,
)
from .app.services.reader import UserSettingsReaderService
from .app.services.save import UserSettings
from .infra.pg.repositories.settings import UserSettingsRepository


class UserSettingsProvider(Provider):
    scope = Scope.REQUEST

    records = provide(UserSettingsRepository, provides=IUserSettingsRecords)
    query = provide(
        UserSettingsReaderService, provides=IUserSettingsReaderService
    )
    settings = provide(UserSettings, provides=IUserSettings)

    @provide(scope=Scope.APP)
    def cache(self, redis: RedisClient | None) -> IUserSettingsCache:
        return RedisRecordCache(
            redis, "downloader:users:settings:v1:", UserSettingsModel
        )
