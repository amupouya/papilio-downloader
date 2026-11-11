from dataclasses import asdict
from datetime import datetime, timezone

from papilio.infra.db.repositories.backends.mysql import MySQLRepository
from sqlalchemy import case, func, or_, select, update
from sqlalchemy.dialects.mysql import insert
from sqlalchemy.orm import aliased
from sqlmodel import col

from src.modules.downloads.domain.changes import (
    JobChange,
    RecoveryChange,
)
from src.modules.downloads.domain.models import DownloadJobModel
from src.modules.downloads.domain.records import (
    AdmissionLoad,
    JobRecord,
    PlaylistInput,
)
from src.modules.downloads.domain.reports import DeliveredSource
from src.modules.downloads.infra.tables import (
    AdmissionGuardTable,
    DownloadJobTable,
)


def record(row: DownloadJobModel) -> JobRecord:
    return JobRecord(
        id=row.id,
        profile=row.profile,
        pipeline=row.pipeline,
        collection_kind=row.collection_kind,
        telegram_ready=row.telegram_ready,
        prepare_event_id=row.prepare_event_id,
        waiting_for=row.waiting_for,
        owner_id=row.owner_id,
        url=row.url,
        status=row.status,
        bytes=row.bytes,
        filename=row.filename,
        error=row.error,
        token=row.token,
        cancel_requested=row.cancel_requested,
        status_message_id=row.status_message_id,
        progress_percent=row.progress_percent,
        progress_basis=row.progress_basis,
        completed_items=row.completed_items,
        total_items=row.total_items,
        source_url=row.source_url,
        media=row.media,
        sent_items=row.sent_items,
        receipt=row.receipt,
        parent_id=row.parent_id,
        parent_position=row.parent_position,
        playlist=PlaylistInput(
            **{**row.playlist, "urls": tuple(row.playlist["urls"])}
        )
        if row.playlist
        else None,
    )


class JobRepository(MySQLRepository[DownloadJobModel]):
    table = DownloadJobTable

    async def by_artifact_token(self, token: str) -> JobRecord | None:
        result = await self.uow.execute(
            select(self.table).where(col(self.table.token) == token).limit(2)
        )
        row = result.scalar_one_or_none()
        return record(row) if row is not None else None

    async def active_transfer(
        self, owner: int, url: str, profile: str, public: bool
    ) -> JobRecord | None:
        t = self.table
        statement = select(t).where(
            col(t.url) == url,
            col(t.profile) == profile,
            col(t.pipeline).is_(True),
            col(t.playlist).is_(None),
            col(t.status).in_(
                ("queued", "downloading", "delivery_queued", "delivering")
            ),
        )
        if not public:
            statement = statement.where(col(t.owner_id) == owner)
        result = await self.uow.execute(
            statement.order_by(col(t.created_at), col(t.id))
            .limit(1)
            .with_for_update()
        )
        row = result.scalar_one_or_none()
        return record(row) if row else None

    async def followers(self, leader: str) -> tuple[JobRecord, ...]:
        result = await self.uow.execute(
            select(self.table)
            .where(
                col(self.table.status) == "waiting_transfer",
                col(self.table.waiting_for) == leader,
            )
            .order_by(col(self.table.created_at), col(self.table.id))
            .limit(100)
            .with_for_update()
        )
        return tuple(record(row) for row in result.scalars())

    async def waiting_leaders(self) -> tuple[str, ...]:
        leader = aliased(self.table)
        ranked = (
            select(
                col(self.table.id).label("id"),
                func.row_number()
                .over(
                    partition_by=col(self.table.waiting_for),
                    order_by=(col(self.table.created_at), col(self.table.id)),
                )
                .label("position"),
            )
            .join(leader, col(leader.id) == col(self.table.waiting_for))
            .where(
                col(self.table.status) == "waiting_transfer",
                col(leader.status).in_(
                    (
                        "completed",
                        "partial",
                        "failed",
                        "cancelled",
                        "delivery_unknown",
                    )
                ),
            )
            .subquery()
        )
        result = await self.uow.execute(
            select(ranked.c.id).where(ranked.c.position == 1).limit(20)
        )
        return tuple(result.scalars())

    async def release_followers(
        self, ids: tuple[str, ...], ready: bool
    ) -> None:
        if ids:
            await self.uow.execute(
                update(self.table)
                .where(
                    col(self.table.id).in_(ids),
                    col(self.table.status) == "waiting_transfer",
                )
                .values(
                    status="queued", waiting_for=None, telegram_ready=ready
                )
                .execution_options(synchronize_session=False)
            )

    async def move_followers(self, previous: str, leader: str) -> None:
        await self.uow.execute(
            update(self.table)
            .where(
                col(self.table.status) == "waiting_transfer",
                col(self.table.waiting_for) == previous,
            )
            .values(waiting_for=leader)
            .execution_options(synchronize_session=False)
        )

    async def by_prepare_event(self, event: str) -> JobRecord | None:
        result = await self.uow.execute(
            select(self.table).where(col(self.table.prepare_event_id) == event)
        )
        row = result.scalar_one_or_none()
        return record(row) if row is not None else None

    async def library_members(
        self, owner: int, urls: tuple[str, ...]
    ) -> list[JobRecord]:
        if not urls:
            return []
        ranked = (
            select(
                col(self.table.id).label("id"),
                func.row_number()
                .over(
                    partition_by=col(self.table.url),
                    order_by=(
                        col(self.table.created_at).desc(),
                        col(self.table.id),
                    ),
                )
                .label("position"),
            )
            .where(
                col(self.table.owner_id) == owner,
                col(self.table.url).in_(urls),
                col(self.table.status) == "completed",
                col(self.table.receipt) > 0,
            )
            .subquery()
        )
        result = await self.uow.execute(
            select(self.table)
            .join(ranked, col(self.table.id) == ranked.c.id)
            .where(ranked.c.position == 1)
        )
        return [record(row) for row in result.scalars()]

    async def completed_collection(
        self, owner: int, url: str, since: datetime
    ) -> JobRecord | None:
        result = await self.uow.execute(
            select(self.table)
            .where(
                col(self.table.owner_id) == owner,
                col(self.table.url) == url,
                col(self.table.status) == "completed",
                col(self.table.token).is_(None),
                col(self.table.receipt) > 0,
                col(self.table.total_items) > 0,
                col(self.table.sent_items) == col(self.table.total_items),
                col(self.table.created_at) >= since,
                func.json_unquote(
                    func.json_extract(self.table.playlist, "$.id")
                )
                == col(self.table.id),
            )
            .order_by(col(self.table.created_at).desc())
            .limit(1)
        )
        row = result.scalar_one_or_none()
        return record(row) if row is not None else None

    async def collection_settlements(self, limit: int) -> list[JobRecord]:
        parent = aliased(self.table)
        result = await self.uow.execute(
            select(self.table)
            .join(parent, col(self.table.parent_id) == col(parent.id))
            .where(
                col(parent.status) == "planning",
                col(self.table.parent_position) == col(parent.completed_items),
                col(self.table.status).in_(
                    (
                        "completed",
                        "partial",
                        "failed",
                        "cancelled",
                        "delivery_unknown",
                    )
                ),
            )
            .order_by(col(self.table.created_at).desc())
            .limit(limit)
        )
        return [record(row) for row in result.scalars()]

    async def cache_candidates(
        self, owner: int, url: str, since: datetime, profile: str = "auto"
    ) -> list[JobRecord]:
        result = await self.uow.execute(
            select(self.table)
            .where(
                col(self.table.owner_id) == owner,
                col(self.table.url) == url,
                col(self.table.profile) == profile,
                col(self.table.telegram_ready).is_(False),
                col(self.table.status) == "completed",
                col(self.table.receipt) > 0,
                col(self.table.token).is_not(None),
                col(self.table.created_at) >= since,
            )
            .order_by(col(self.table.created_at).desc())
            .limit(10)
        )
        return [record(row) for row in result.scalars()]

    async def protected_artifacts(self) -> tuple[str, ...]:
        result = await self.uow.execute(
            select(col(self.table.id), col(self.table.token)).where(
                col(self.table.status).in_(
                    (
                        "downloading",
                        "delivering",
                        "delivery_queued",
                        "delivery_unknown",
                    )
                ),
                col(self.table.token).is_not(None),
            )
        )
        return tuple(f"{job}-{token}" for job, token in result.all())

    async def delivered_sources(
        self, owner: int
    ) -> tuple[DeliveredSource, ...]:
        # sent_items is advanced in the same transaction as the item receipt
        # and its quota evidence, including known portions of partial sends.
        count = case(
            (col(self.table.sent_items) > 0, col(self.table.sent_items)),
            (
                (col(self.table.status) == "completed")
                & (col(self.table.receipt) > 0)
                & (
                    (col(self.table.total_items) <= 1)
                    | col(self.table.total_items).is_(None)
                ),
                1,
            ),
            else_=0,
        )
        authority = func.lower(func.substring_index(self.table.url, "/", 3))
        result = await self.uow.execute(
            select(authority, func.sum(count))
            .where(
                col(self.table.owner_id) == owner,
            )
            .where(
                or_(
                    col(self.table.playlist).is_(None),
                    func.json_length(
                        func.json_extract(self.table.playlist, "$.urls")
                    )
                    == 1,
                )
            )
            .where(
                or_(
                    col(self.table.playlist).is_(None),
                    func.json_unquote(
                        func.json_extract(self.table.playlist, "$.id")
                    )
                    != col(self.table.id),
                )
            )
            .group_by(authority)
            .having(func.sum(count) > 0)
        )
        return tuple(
            DeliveredSource(url, int(files)) for url, files in result.all()
        )

    async def by_key(self, owner: int, key: str) -> JobRecord | None:
        result = await self.uow.execute(
            select(self.table)
            .where(
                col(self.table.owner_id) == owner,
                col(self.table.request_key) == key,
            )
            .execution_options(populate_existing=True)
        )
        row = result.scalar_one_or_none()
        return record(row) if row is not None else None

    async def gate(self) -> None:
        stmt = insert(AdmissionGuardTable).values(id=1)
        await self.uow.execute(
            stmt.on_duplicate_key_update(id=stmt.inserted.id)
        )
        await self.uow.execute(
            select(AdmissionGuardTable)
            .where(
                col(AdmissionGuardTable.id) == 1,
            )
            .with_for_update()
        )

    async def admission_load(
        self,
        owner: int,
        statuses: tuple[str, ...],
        *,
        telegram_ready: bool | None = None,
    ) -> AdmissionLoad:
        # Count the selected lane globally, but enforce ownership limits across
        # both lanes. The admission transaction holds the existing DB gate.
        total = (
            func.count()
            if telegram_ready is None
            else func.coalesce(
                func.sum(
                    case(
                        (
                            col(self.table.telegram_ready).is_(telegram_ready),
                            1,
                        ),
                        else_=0,
                    )
                ),
                0,
            )
        )
        counts = (
            await self.uow.execute(
                select(
                    total,
                    func.coalesce(
                        func.sum(
                            case(
                                (col(self.table.owner_id) == owner, 1), else_=0
                            )
                        ),
                        0,
                    ),
                ).where(
                    col(self.table.status).in_(statuses),
                    col(self.table.parent_id).is_(None),
                )
            )
        ).one()
        return AdmissionLoad(int(counts[0]), int(counts[1]))

    async def retryable_children(
        self, owner: int, parent: str
    ) -> tuple[str, ...]:
        rows = (
            await self.uow.execute(
                select(col(self.table.url))
                .where(
                    col(self.table.owner_id) == owner,
                    col(self.table.parent_id) == parent,
                    col(self.table.status).in_(("failed", "cancelled")),
                )
                .order_by(col(self.table.parent_position))
            )
        ).scalars()
        return tuple(rows)

    async def active_owners(self, statuses: tuple[str, ...]) -> list[int]:
        result = await self.uow.execute(
            select(col(self.table.owner_id))
            .where(
                col(self.table.status).in_(statuses),
                col(self.table.parent_id).is_(None),
            )
            .with_for_update()
        )
        return list(result.scalars())

    async def by_ids(self, ids: tuple[str, ...]) -> tuple[JobRecord, ...]:
        if not ids:
            return ()
        rows = (
            await self.uow.execute(
                select(self.table).where(col(self.table.id).in_(ids))
            )
        ).scalars()
        return tuple(record(row) for row in rows)

    async def insert(self, job: JobRecord, key: str) -> None:
        await self.create(
            DownloadJobModel(
                id=job.id,
                profile=job.profile,
                pipeline=job.pipeline,
                collection_kind=job.collection_kind,
                telegram_ready=job.telegram_ready,
                prepare_event_id=job.prepare_event_id,
                waiting_for=job.waiting_for,
                owner_id=job.owner_id,
                request_key=key,
                parent_id=job.parent_id,
                parent_position=job.parent_position,
                status=job.status,
                url=job.url,
                playlist=asdict(job.playlist)
                if job.playlist is not None
                else None,
                status_message_id=job.status_message_id,
                created_at=datetime.now(timezone.utc).replace(tzinfo=None),
            )
        )

    async def get(self, id: str, lock: bool = False) -> JobRecord | None:
        stmt = select(self.table).where(col(self.table.id) == id)
        if lock:
            stmt = stmt.with_for_update()
        result = await self.uow.execute(
            stmt.execution_options(populate_existing=True)
        )
        row = result.scalar_one_or_none()
        return record(row) if row is not None else None

    async def by_owner(
        self, owner: int, offset: int = 0, limit: int = 10
    ) -> list[JobRecord]:
        result = await self.uow.execute(
            select(self.table)
            .where(
                col(self.table.owner_id) == owner,
            )
            .order_by(col(self.table.created_at).desc(), col(self.table.id))
            .offset(offset)
            .limit(limit)
        )
        return [record(row) for row in result.scalars()]

    async def library(
        self, owner: int, term: str, offset: int, limit: int
    ) -> list[JobRecord]:
        statement = select(self.table).where(
            col(self.table.owner_id) == owner,
            col(self.table.status) == "completed",
            col(self.table.receipt) > 0,
        )
        if term:
            pattern = f"%{term}%"
            statement = statement.where(
                col(self.table.filename).like(pattern)
                | col(self.table.url).like(pattern)
                | func.json_unquote(
                    func.json_extract(self.table.playlist, "$.title")
                ).like(pattern)
            )
        result = await self.uow.execute(
            statement.order_by(
                col(self.table.created_at).desc(), col(self.table.id)
            )
            .offset(offset)
            .limit(limit)
        )
        return [record(row) for row in result.scalars()]

    async def known_member_urls(
        self, owner: int, urls: tuple[str, ...]
    ) -> tuple[str, ...]:
        if not urls:
            return ()
        result = await self.uow.execute(
            select(col(self.table.url)).where(
                col(self.table.owner_id) == owner,
                col(self.table.url).in_(urls),
                col(self.table.status).in_(
                    ("completed", "partial", "delivery_unknown")
                ),
            )
        )
        return tuple(result.scalars())

    async def change(self, id: str, change: JobChange) -> None:
        await self.uow.execute(
            update(self.table)
            .where(col(self.table.id) == id)
            .values(**change.model_dump())
            .execution_options(synchronize_session=False)
        )

    async def recover_expired(
        self, before: datetime, status: str, change: RecoveryChange
    ) -> None:
        await self.uow.execute(
            update(self.table)
            .where(
                col(self.table.status) == status,
                col(self.table.lease_until) < before,
            )
            .values(**change.model_dump())
            .execution_options(synchronize_session=False)
        )

    async def pending(self, status: str, limit: int) -> list[str]:
        result = await self.uow.execute(
            select(col(self.table.id))
            .where(col(self.table.status) == status)
            .order_by(col(self.table.created_at))
            .limit(limit)
        )
        return list(result.scalars())
