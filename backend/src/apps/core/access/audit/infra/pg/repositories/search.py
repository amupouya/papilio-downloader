"""Read a filtered page of audit history from PostgreSQL."""

from papilio.infra.db.repositories.backends.postgresql import PGReader
from papilio.infra.db.tools.read import fetch_page
from papilio.schemas.results import PagedType
from sqlmodel import col

from src.apps.core.access.audit.domain.dtos.search import AuditSearch
from src.apps.core.access.audit.domain.models.db import AuditModel
from src.apps.core.access.audit.infra.pg.sql.search import select_records
from src.apps.core.access.audit.infra.pg.tables import AuditTable


class AuditReader(PGReader):
    async def search(
        self,
        data: AuditSearch,
        *,
        limit: int,
        offset: int,
        actor_id: int | None = None,
    ) -> PagedType[AuditModel]:
        """Read a bounded page and its matching total.

        Args:
            data: Original validated filters and sort selection.
            limit: Maximum number of records.
            offset: Number of matching records to skip.
            actor_id: Historical actor identity or None for the global list.

        Returns:
            Ordered records and their total before paging.
        """
        stmt = select_records(data)
        if actor_id is not None:
            stmt = stmt.where(col(AuditTable.actor_id) == actor_id)
        page = await fetch_page(self.uow, stmt, limit=limit, offset=offset)
        return page
