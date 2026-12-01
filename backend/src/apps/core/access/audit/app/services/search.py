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

    async def search(self, data: AuditSearch) -> PagedType[AuditModel]:
        """List matching history using the panel's paging controls.

        Args:
            data: Original validated search input.

        Returns:
            Matching audit page and total.
        """
        AuditSearchValidator.check(data)
        page = await self.reader.search(
            data,
            limit=data.per_page,
            offset=(data.page - 1) * data.per_page,
        )
        return page

    async def get_options(self) -> AuditOptions:
        """Read filter options for the full audit collection.

        Returns:
            Actor and action counts and UTC creation bounds.
        """
        options = await self.filters.get_options()
        return options
