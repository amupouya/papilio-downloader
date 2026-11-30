from dishka import Provider, Scope, provide
from papilio.infra.redis.client import RedisClient

from src.apps.telegram.appearance.buttons.app.interfaces.records import (
    ITelegramButtonReaderService,
    ITelegramButtonRecords,
    ITelegramButtons,
)
from src.apps.telegram.appearance.buttons.app.services.records import (
    TelegramButtons,
)
from src.shared.infra.redis.store import RedisRecordCache

from .app.interfaces.cache import ITelegramButtonCache
from .app.services.reader import TelegramButtonReaderService
from .domain.dtos.snapshots import TelegramButtonSettings
from .infra.pg.repositories.records import (
    TelegramButtonRepository,
)


class TelegramButtonsProvider(Provider):
    scope = Scope.REQUEST

    records = provide(
        TelegramButtonRepository, provides=ITelegramButtonRecords
    )
    buttons = provide(TelegramButtons, provides=ITelegramButtons)
    queries = provide(
        TelegramButtonReaderService, provides=ITelegramButtonReaderService
    )

    @provide(scope=Scope.APP)
    def cache(self, redis: RedisClient | None) -> ITelegramButtonCache:
        return RedisRecordCache(
            redis, "downloader:telegram:buttons:v1:", TelegramButtonSettings
        )
