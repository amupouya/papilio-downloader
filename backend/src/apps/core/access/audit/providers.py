"""Bind audit operations to the shared request PostgreSQL UoW."""

from dishka import Provider, Scope, alias, provide

from src.apps.core.access.audit.app.interfaces.records import IAuditWriter
from src.apps.core.access.audit.app.interfaces.repositories import (
    IAuditReader,
    IAuditRepository,
)
from src.apps.core.access.audit.app.services.records import AuditService
from src.apps.core.access.audit.app.services.search import AuditSearchService
from src.apps.core.access.audit.infra.pg.repositories.records import (
    AuditRepository,
)
from src.apps.core.access.audit.infra.pg.repositories.search import AuditReader


class AuditProvider(Provider):
    scope = Scope.REQUEST

    repo = provide(AuditRepository, provides=IAuditRepository)
    service = provide(AuditService)
    writer = alias(AuditService, provides=IAuditWriter)
    reader = provide(AuditReader, provides=IAuditReader)
    query = provide(AuditSearchService)
