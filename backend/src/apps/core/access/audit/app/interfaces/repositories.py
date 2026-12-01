"""PostgreSQL contracts consumed by the application services."""

from collections.abc import Sequence
from typing import Protocol

from papilio.schemas.results import PagedType

from src.apps.core.access.audit.domain.dtos.search import AuditSearch
from src.apps.core.access.audit.domain.models.db import AuditModel
from src.apps.core.access.audit.domain.models.filters import AuditOptions


class IAuditRepository(Protocol):
    async def bulk_create(
        self, data: Sequence[AuditModel]
    ) -> Sequence[AuditModel]: ...

    async def create(self, data: AuditModel) -> AuditModel: ...


class IAuditReader(Protocol):
    async def search(
        self,
        data: AuditSearch,
        *,
        limit: int,
        offset: int,
        actor_id: int | None = None,
    ) -> PagedType[AuditModel]: ...


class IAuditFilterReader(Protocol):
    async def get_options(
        self, *, actor_id: int | None = None
    ) -> AuditOptions: ...
