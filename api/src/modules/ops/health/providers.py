from dishka import Provider, Scope, provide

from src.modules.ops.health.app.queries import HealthQueries
from src.modules.ops.health.infra.status import DependencyStatus
from src.modules.ops.health.interfaces import Dependencies, IHealthQueries


class HealthProvider(Provider):
    scope = Scope.REQUEST
    dependencies = provide(DependencyStatus, provides=Dependencies)
    status = provide(HealthQueries, provides=IHealthQueries)
