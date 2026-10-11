from datetime import datetime, timedelta, timezone

from papilio.infra.db.repositories.backends.mysql import MySQLRepository
from sqlalchemy import select, update
from sqlalchemy.dialects.mysql import insert
from sqlmodel import col

from src.modules.downloads.domain.models import DownloadJobModel
from src.modules.downloads.domain.records import JobRecord, Rejected
from src.modules.downloads.infra.tables import (
    AdmissionGuardTable,
    DownloadJobTable,
)


def record(row: DownloadJobModel) -> JobRecord:
    return JobRecord(
        id=row.id,
        owner_id=row.owner_id,
        url=row.url,
        status=row.status,
        bytes=row.bytes,
        filename=row.filename,
        error=row.error,
        token=row.token,
        cancel_requested=row.cancel_requested,
    )


class JobRepository(MySQLRepository[DownloadJobModel]):
    table = DownloadJobTable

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

    async def capacity(self, owner: int) -> None:
        result = await self.uow.execute(
            select(col(self.table.owner_id))
            .where(
                col(self.table.status).in_(
                    (
                        "queued",
                        "downloading",
                        "delivering",
                        "delivery_unknown",
                    )
                ),
            )
            .with_for_update()
        )
        owners = list(result.scalars())
        if len(owners) >= 20 or owners.count(owner) >= 2:
            raise Rejected("busy")

    async def insert(self, job: JobRecord, key: str) -> None:
        await self.create(
            DownloadJobModel(
                id=job.id,
                owner_id=job.owner_id,
                request_key=key,
                url=job.url,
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

    async def by_owner(self, owner: int) -> list[JobRecord]:
        result = await self.uow.execute(
            select(self.table)
            .where(
                col(self.table.owner_id) == owner,
            )
            .order_by(col(self.table.created_at).desc())
            .limit(10)
        )
        return [record(row) for row in result.scalars()]

    async def _change(self, id: str, **changes: object) -> None:
        await self.uow.execute(
            update(self.table)
            .where(
                col(self.table.id) == id,
            )
            .values(**changes)
            .execution_options(synchronize_session=False)
        )

    async def claim(self, id: str, token: str) -> JobRecord | None:
        job = await self.get(id, lock=True)
        if not job or job.status != "queued":
            return None
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        await self._change(
            id,
            status="downloading",
            token=token,
            lease_until=now + timedelta(seconds=240),
        )
        return await self.get(id)

    async def progress(self, id: str, token: str, size: int) -> bool:
        job = await self.get(id, lock=True)
        if (
            not job
            or job.token != token
            or job.status != "downloading"
            or job.cancel_requested
        ):
            return False
        await self._change(id, bytes=size)
        return True

    async def delivering(
        self, id: str, token: str, size: int, filename: str
    ) -> bool:
        if not await self.progress(id, token, size):
            return False
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        await self._change(
            id,
            status="delivering",
            filename=filename,
            lease_until=now + timedelta(seconds=180),
        )
        return True

    async def finish(
        self,
        id: str,
        token: str,
        status: str,
        error: str | None,
        receipt: int | None = None,
    ) -> bool:
        job = await self.get(id, lock=True)
        if (
            not job
            or job.token != token
            or job.status not in ("downloading", "delivering")
        ):
            return False
        if status == "completed" and (
            job.status != "delivering" or receipt is None or receipt <= 0
        ):
            raise ValueError("Completion requires a delivery receipt")
        await self._change(
            id, status=status, error=error, receipt=receipt, lease_until=None
        )
        return True

    async def cancel(self, id: str, owner: int) -> str:
        job = await self.get(id, lock=True)
        if not job or job.owner_id != owner:
            raise Rejected("not_found")
        if job.status == "queued":
            await self._change(id, status="cancelled")
            return "cancelled"
        if job.status == "downloading":
            await self._change(id, cancel_requested=True)
            return "cancel_requested"
        raise Rejected("cannot_cancel")

    async def recover(self) -> list[str]:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        await self.uow.execute(
            update(self.table)
            .where(
                col(self.table.status) == "delivering",
                col(self.table.lease_until) < now,
            )
            .values(
                status="delivery_unknown",
                error="delivery_unknown",
                lease_until=None,
            )
            .execution_options(synchronize_session=False)
        )
        await self.uow.execute(
            update(self.table)
            .where(
                col(self.table.status) == "downloading",
                col(self.table.lease_until) < now,
            )
            .values(status="queued", token=None)
            .execution_options(synchronize_session=False)
        )
        result = await self.uow.execute(
            select(col(self.table.id))
            .where(
                col(self.table.status) == "queued",
            )
            .order_by(col(self.table.created_at))
            .limit(20)
        )
        return list(result.scalars())
