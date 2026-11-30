from collections.abc import Sequence
from datetime import datetime, timedelta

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
    ClaimedDownload,
    DownloadJobCompletion,
    DownloadJobSummary,
    DownloadJobView,
)
from src.apps.core.downloader.handler.domain.status import DownloadStatus
from src.apps.core.downloader.handler.infra.pg.mappers.items import (
    DownloadJobItemsMapper,
)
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

    async def mark_unqueued(self, ids: Sequence[int]) -> None:
        """Fail refused publications without overwriting a worker's claim.

        Args:
            ids: Job IDs the local publisher could not hand off.
        """
        stmt = (
            update(self.table)
            .where(
                col(self.table.id).in_(ids),
                col(self.table.status) == DownloadStatus.READY,
            )
            .values(
                status=DownloadStatus.FAILED,
                failure="download_queue_unavailable",
                updated_at=func.now(),
            )
        )
        await self.uow.execute(stmt)

    async def claim(self, download_id: int) -> ClaimedDownload | None:
        """Claim a ready job and return its immutable inputs."""
        stmt = (
            update(self.table)
            .where(
                col(self.table.id) == download_id,
                col(self.table.status) == DownloadStatus.READY,
            )
            .values(status=DownloadStatus.RUNNING, updated_at=func.now())
            .returning(
                col(self.table.source_url), col(self.table.output_format)
            )
        )
        result = await self.uow.execute(stmt)
        row = result.tuples().one_or_none()
        return ClaimedDownload(*row) if row is not None else None

    async def mark_stale_running(self, *, age: timedelta, limit: int) -> int:
        """Mark one bounded batch with no recorded result as unknown.

        Args:
            age: Minimum time since the claim, measured on the database clock.
            limit: Maximum number of jobs changed in oldest-first order.
        Returns:
            Number of changed rows.
        """
        identity = col(self.table.id)
        updated_at = col(self.table.updated_at)
        running = col(self.table.status) == DownloadStatus.RUNNING
        stale = (
            select(identity)
            .where(running, updated_at < func.now() - age)
            .order_by(updated_at, identity)
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
        stmt = (
            update(self.table)
            .where(identity.in_(stale), running)
            .values(
                status=DownloadStatus.UNKNOWN,
                failure="download_execution_stale",
                updated_at=func.now(),
            )
            .returning(identity)
        )
        result = await self.uow.execute(stmt)
        return len(result.scalars().all())

    async def finish(
        self,
        download_id: int,
        completion: DownloadJobCompletion,
    ) -> datetime | None:
        """Persist one accepted completion and return the database time.

        Args:
            download_id: Identity of the claimed job.
            completion: Terminal state and the observed file outcomes.
        Returns:
            The UTC-capable database timestamp, or None for no eligible job.
        """
        items = DownloadJobItemsMapper.to_records(
            completion.items, completion.channel
        )
        stmt = (
            update(self.table)
            .where(
                col(self.table.id) == download_id,
                col(self.table.status).in_(
                    (DownloadStatus.RUNNING, DownloadStatus.UNKNOWN)
                ),
            )
            .values(
                status=completion.status,
                items=items,
                failure=completion.failure,
                updated_at=func.now(),
            )
            .returning(col(self.table.updated_at))
        )
        result = await self.uow.execute(stmt)
        return result.scalar_one_or_none()

    async def state_owned(
        self, profile_id: int, download_id: int
    ) -> DownloadStatus | None:
        """Read only the current state for an owned job."""
        stmt = select(col(self.table.status)).where(
            col(self.table.id) == download_id,
            col(self.table.profile_id) == profile_id,
        )
        result = await self.uow.execute(stmt)
        return result.scalar_one_or_none()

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
            outcome = None
        else:
            outcome = DownloadJobView(
                row[0], row[1], tuple(row[2] or ()), row[3]
            )
        return outcome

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
