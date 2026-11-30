from dishka import Provider, Scope, provide
from papilio.infra.redis.client import RedisClient

from src.apps.telegram.appearance.settings.app.interfaces.records import (
    ITelegramSettingRecords,
    ITelegramSettings,
    ITelegramSettingsReaderService,
)
from src.apps.telegram.appearance.settings.app.services.records import (
    TelegramSettings,
)
from src.apps.telegram.appearance.settings.domain.models.db import (
    TelegramSettingModel,
)
from src.shared.infra.redis.store import RedisRecordCache

from .app.interfaces.cache import ITelegramSettingCache
from .app.services.reader import TelegramSettingsReaderService
from .infra.pg.repositories.records import (
    TelegramSettingRepository,
)


class TelegramSettingsProvider(Provider):
    scope = Scope.REQUEST

    records = provide(
        TelegramSettingRepository, provides=ITelegramSettingRecords
    )
    settings = provide(TelegramSettings, provides=ITelegramSettings)
    queries = provide(
        TelegramSettingsReaderService, provides=ITelegramSettingsReaderService
    )

    @provide(scope=Scope.APP)
    def cache(self, redis: RedisClient | None) -> ITelegramSettingCache:
        return RedisRecordCache(
            redis, "downloader:telegram:settings:v1:", TelegramSettingModel
        )
