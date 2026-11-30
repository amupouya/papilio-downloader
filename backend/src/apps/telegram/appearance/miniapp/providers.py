from dishka import Provider, Scope, provide
from papilio.infra.redis.client import RedisClient

from src.shared.cache.redis import RedisRecordCache

from .app.interfaces.cache import IMiniAppAppearanceCache
from .app.interfaces.records import (
    IMiniAppAppearanceQuery,
    IMiniAppAppearanceRecords,
    IMiniAppAppearanceService,
)
from .app.queries.records import MiniAppAppearanceQuery
from .app.services.records import MiniAppAppearanceService
from .domain.models.records import MiniAppAppearanceModel
from .infra.pg.repositories.records import MiniAppAppearanceRepository


class MiniAppAppearanceProvider(Provider):
    scope = Scope.REQUEST

    records = provide(
        MiniAppAppearanceRepository, provides=IMiniAppAppearanceRecords
    )
    query = provide(MiniAppAppearanceQuery, provides=IMiniAppAppearanceQuery)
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
