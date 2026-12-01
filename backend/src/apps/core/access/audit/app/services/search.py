"""Panel search over committed audit operations."""

from papilio.schemas.results import PagedType

from src.apps.core.access.audit.app.interfaces.repositories import (
    IAuditFilterReader,
    IAuditReader,
)
from src.apps.core.access.audit.app.validators.search import (
    AuditSearchValidator,
)
from src.apps.core.access.audit.domain.dtos.search import AuditSearch
from src.apps.core.access.audit.domain.models.db import AuditModel
from src.apps.core.access.audit.domain.models.filters import AuditOptions


class AuditSearchService:
    def __init__(
        self, reader: IAuditReader, filters: IAuditFilterReader
    ) -> None:
        """Bind reads to the current PostgreSQL request.

        Args:
            reader: Audit search and paging reader.
            filters: Collection-wide filter reader.

        Returns:
            None.
        """
        self.reader = reader
        self.filters = filters

    async def search(
        self, data: AuditSearch, *, actor_id: int | None = None
    ) -> PagedType[AuditModel]:
        """List matching history using the panel's paging controls.

        Args:
            data: Original validated search input.
            actor_id: Historical actor identity or None for the global list.

        Returns:
            Matching audit page and total.
        """
        AuditSearchValidator.check(data)
        page = await self.reader.search(
            data,
            limit=data.per_page,
            offset=(data.page - 1) * data.per_page,
            actor_id=actor_id,
        )
        return page

    async def get_options(
        self, *, actor_id: int | None = None
    ) -> AuditOptions:
        """Read action counts and time bounds for one audit collection.

        Args:
            actor_id: Historical actor identity or None for the global list.

        Returns:
            Observed action counts and UTC creation bounds.
        """
        options = await self.filters.get_options(actor_id=actor_id)
        return options
