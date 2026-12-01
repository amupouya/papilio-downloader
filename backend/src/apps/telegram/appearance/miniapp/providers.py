from dishka import Provider, Scope, provide
from papilio.infra.redis.client import RedisClient

from src.apps.telegram.appearance.miniapp.domain.models.db import (
    MiniAppAppearanceModel,
)
from src.shared.infra.redis.store import RedisRecordCache

from .app.interfaces.appearance import (
    IMiniAppAppearanceReaderService,
    IMiniAppAppearanceRecords,
    IMiniAppAppearanceService,
)
from .app.interfaces.cache import IMiniAppAppearanceCache
from .app.services.reader import MiniAppAppearanceReaderService
from .app.services.save import MiniAppAppearanceService
from .infra.pg.repositories.crud import MiniAppAppearanceRepository


class MiniAppAppearanceProvider(Provider):
    scope = Scope.REQUEST

    records = provide(
        MiniAppAppearanceRepository, provides=IMiniAppAppearanceRecords
    )
    query = provide(
        MiniAppAppearanceReaderService,
        provides=IMiniAppAppearanceReaderService,
    )
    service = provide(
        MiniAppAppearanceService, provides=IMiniAppAppearanceService
    )

    @provide(scope=Scope.APP)
    def cache(self, redis: RedisClient | None) -> IMiniAppAppearanceCache:
        return RedisRecordCache(
            redis,
            "downloader:telegram:mini-app-appearance:v1:",
            MiniAppAppearanceModel,
        )
