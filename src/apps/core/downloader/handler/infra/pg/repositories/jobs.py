from collections.abc import Sequence

from papilio.infra.db.repositories.backends.postgresql import (
    PGPersistenceRepository,
)
from papilio.schemas.results import PagedType
from sqlalchemy import func, literal, select, update
from sqlmodel import col

from src.apps.core.downloader.handler.domain.models.jobs import (
    DownloadJobModel,
)
from src.apps.core.downloader.handler.domain.results.jobs import (
    DownloadJobSummary,
    DownloadJobView,
    JobItem,
)
from src.apps.core.downloader.handler.domain.status import DownloadStatus
from src.apps.core.downloader.handler.infra.pg.tables import DownloadJobTable


class DownloadJobRepository(PGPersistenceRepository[DownloadJobModel]):
    table = DownloadJobTable

    async def page_owned(
        self,
        profile_id: int,
        status: DownloadStatus | None,
        *,
        limit: int,
        offset: int,
    ) -> PagedType[DownloadJobSummary]:
        """Read a status page and total without source or result data."""
        identity = col(self.table.id)
        state = col(self.table.status)
        query = select(identity, state).where(
            col(self.table.profile_id) == profile_id
        )
        if status is not None:
            query = query.where(state == status)
        total = await self.uow.execute(
            select(func.count()).select_from(query.subquery())
        )
        result = await self.uow.execute(
            query.order_by(col(self.table.created_at).desc(), identity.desc())
            .limit(limit)
            .offset(offset)
        )
        return PagedType(
            items=[
                DownloadJobSummary(id, status)
                for id, status in result.tuples()
            ],
            total_items=total.scalar_one(),
        )

    async def cancel_ready(self, profile_id: int, download_id: int) -> bool:
        """Change a ready job for its owner only if it has not been claimed."""
        stmt = (
            update(self.table)
            .where(
                col(self.table.id) == download_id,
                col(self.table.profile_id) == profile_id,
                col(self.table.status) == DownloadStatus.READY,
            )
            .values(status=DownloadStatus.CANCELLED)
            .returning(col(self.table.id))
        )
        result = await self.uow.execute(stmt)
        return result.scalar_one_or_none() is not None

    async def is_owned_ready(self, profile_id: int, download_id: int) -> bool:
        """Check queue eligibility without fetching the job's results."""
        eligible = select(literal(1)).where(
            col(self.table.id) == download_id,
            col(self.table.profile_id) == profile_id,
            col(self.table.status) == DownloadStatus.READY,
        )
        result = await self.uow.execute(select(eligible.exists()))
        return result.scalar_one()

    async def claim(self, download_id: int) -> str | None:
        """Atomically claim a ready job once, returning only its source URL."""
        stmt = (
            update(self.table)
            .where(
                col(self.table.id) == download_id,
                col(self.table.status) == DownloadStatus.READY,
            )
            .values(status=DownloadStatus.RUNNING)
            .returning(col(self.table.source_url))
        )
        result = await self.uow.execute(stmt)
        return result.scalar_one_or_none()

    async def finish(
        self,
        download_id: int,
        status: DownloadStatus,
        items: list[JobItem],
        failure: str | None,
    ) -> bool:
        """Persist the ordered outcome only for a previously claimed job."""
        stmt = (
            update(self.table)
            .where(
                col(self.table.id) == download_id,
                col(self.table.status) == DownloadStatus.RUNNING,
            )
            .values(status=status, items=items, failure=failure)
            .returning(col(self.table.id))
        )
        result = await self.uow.execute(stmt)
        return result.scalar_one_or_none() is not None

    async def find_owned(
        self, profile_id: int, download_id: int
    ) -> DownloadJobView | None:
        """Return status for the owner without fetching the source link."""
        stmt = select(
            col(self.table.id),
            col(self.table.status),
            col(self.table.items),
            col(self.table.failure),
        ).where(
            col(self.table.id) == download_id,
            col(self.table.profile_id) == profile_id,
        )
        result = await self.uow.execute(stmt)
        row = result.tuples().one_or_none()
        if row is None:
            return None
        return DownloadJobView(row[0], row[1], tuple(row[2] or ()), row[3])

    async def find_owned_ids(
        self, profile_id: int, ids: Sequence[int]
    ) -> Sequence[DownloadJobView]:
        """Read a bounded set of status projections, without source URLs."""
        stmt = select(
            col(self.table.id),
            col(self.table.status),
            col(self.table.items),
            col(self.table.failure),
        ).where(
            col(self.table.id).in_(ids),
            col(self.table.profile_id) == profile_id,
        )
        result = await self.uow.execute(stmt)
        return [
            DownloadJobView(id, status, tuple(items or ()), failure)
            for id, status, items, failure in result.tuples()
        ]
