"""Bind audit operations to the shared request PostgreSQL UoW."""

from dishka import Provider, Scope, alias, provide

from src.apps.core.access.audit.app.interfaces.append import IAuditWriter
from src.apps.core.access.audit.app.interfaces.repositories import (
    IAuditFilterReader,
    IAuditReader,
    IAuditRepository,
)
from src.apps.core.access.audit.app.services.append import AuditService
from src.apps.core.access.audit.app.services.search import AuditSearchService
from src.apps.core.access.audit.infra.pg.repositories.append import (
    AuditRepository,
)
from src.apps.core.access.audit.infra.pg.repositories.filters import (
    AuditFilterReader,
)
from src.apps.core.access.audit.infra.pg.repositories.search import AuditReader


class AuditProvider(Provider):
    scope = Scope.REQUEST

    repo = provide(AuditRepository, provides=IAuditRepository)
    service = provide(AuditService)
    writer = alias(AuditService, provides=IAuditWriter)
    reader = provide(AuditReader, provides=IAuditReader)
    filters = provide(AuditFilterReader, provides=IAuditFilterReader)
    query = provide(AuditSearchService)
