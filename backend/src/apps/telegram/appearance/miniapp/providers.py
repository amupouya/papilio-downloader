from dishka import Provider, Scope, provide

from .app.interfaces.cache import IMiniAppAppearanceCache
from .app.interfaces.records import (
    IMiniAppAppearanceQuery,
    IMiniAppAppearanceRecords,
    IMiniAppAppearanceService,
)
from .app.queries.records import MiniAppAppearanceQuery
from .app.services.records import MiniAppAppearanceService
from .infra.pg.repositories.records import MiniAppAppearanceRepository
from .infra.redis.repositories.records import MiniAppAppearanceCache


class MiniAppAppearanceProvider(Provider):
    scope = Scope.REQUEST

    records = provide(
        MiniAppAppearanceRepository, provides=IMiniAppAppearanceRecords
    )
    query = provide(MiniAppAppearanceQuery, provides=IMiniAppAppearanceQuery)
    service = provide(
        MiniAppAppearanceService, provides=IMiniAppAppearanceService
    )
    cache = provide(
        MiniAppAppearanceCache,
        provides=IMiniAppAppearanceCache,
        scope=Scope.APP,
    )
