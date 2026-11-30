from dishka import Provider, Scope, provide
from papilio.infra.redis.client import RedisClient

from src.apps.telegram.appearance.settings.app.interfaces.records import (
    ITelegramSettingRecords,
    ITelegramSettings,
    ITelegramSettingsQuery,
)
from src.apps.telegram.appearance.settings.app.services.records import (
    TelegramSettings,
)
from src.shared.cache.redis import RedisRecordCache

from .app.interfaces.cache import ITelegramSettingCache
from .app.queries.records import TelegramSettingsQuery
from .domain.models.records import TelegramSettingModel
from .infra.pg.repositories.records import (
    TelegramSettingRepository,
)


class TelegramSettingsProvider(Provider):
    scope = Scope.REQUEST

    records = provide(
        TelegramSettingRepository, provides=ITelegramSettingRecords
    )
    settings = provide(TelegramSettings, provides=ITelegramSettings)
    queries = provide(TelegramSettingsQuery, provides=ITelegramSettingsQuery)

    @provide(scope=Scope.APP)
    def cache(self, redis: RedisClient | None) -> ITelegramSettingCache:
        return RedisRecordCache(
            redis, "downloader:telegram:settings:v1:", TelegramSettingModel
        )
