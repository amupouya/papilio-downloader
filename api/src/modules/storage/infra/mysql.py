from dataclasses import asdict
from datetime import datetime, timezone

from papilio.infra.db.repositories.backends.mysql import MySQLRepository
from sqlalchemy import select
from sqlalchemy.dialects.mysql import insert
from sqlmodel import col

from src.modules.storage.domain.collections import ArchiveReceipt, StoredObject
from src.modules.storage.domain.models import ArchiveManifestModel
from src.modules.storage.infra.tables import ArchiveManifestTable


def receipt(row: ArchiveManifestModel) -> ArchiveReceipt:
    return ArchiveReceipt(
        id=row.job_id,
        token=row.token,
        objects=tuple(StoredObject(**value) for value in row.objects),
    )


class ArchiveRepository(MySQLRepository[ArchiveManifestModel]):
    table = ArchiveManifestTable

    async def get(self, token: str) -> ArchiveReceipt | None:
        result = await self.uow.execute(
            select(self.table)
            .where(col(self.table.token) == token)
            .execution_options(populate_existing=True)
        )
        row = result.scalar_one_or_none()
        return receipt(row) if row else None

    async def add(self, value: ArchiveReceipt) -> None:
        statement = insert(self.table).values(
            token=value.token,
            job_id=value.id,
            objects=[asdict(item) for item in value.objects],
            created_at=datetime.now(timezone.utc).replace(tzinfo=None),
        )
        await self.uow.execute(
            statement.on_duplicate_key_update(token=col(self.table.token))
        )
        persisted = await self.get(value.token)
        if persisted != value:
            raise ValueError("archive_manifest_conflict")
