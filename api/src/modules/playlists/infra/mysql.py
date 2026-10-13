from datetime import datetime, timezone

from papilio.infra.db.repositories.backends.mysql import MySQLRepository
from sqlalchemy import select, update
from sqlalchemy.dialects.mysql import insert
from sqlmodel import col

from src.modules.playlists.domain.models import PlaylistModel
from src.modules.playlists.domain.records import PlaylistRecord
from src.modules.playlists.infra.tables import (
    PlaylistGuardTable,
    PlaylistTable,
)


def record(row: PlaylistModel) -> PlaylistRecord:
    return PlaylistRecord(
        row.id,
        row.owner_id,
        row.title,
        row.revision,
        tuple(row.urls),
        row.deleted,
        row.creation_title,
    )


class PlaylistRepository(MySQLRepository[PlaylistModel]):
    table = PlaylistTable

    async def gate(self) -> None:
        stmt = insert(PlaylistGuardTable).values(id=1)
        await self.uow.execute(
            stmt.on_duplicate_key_update(id=stmt.inserted.id)
        )
        await self.uow.execute(
            select(PlaylistGuardTable)
            .where(col(PlaylistGuardTable.id) == 1)
            .with_for_update()
        )

    async def by_key(self, owner: int, key: str) -> PlaylistRecord | None:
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

    async def list(self, owner: int) -> tuple[PlaylistRecord, ...]:
        result = await self.uow.execute(
            select(self.table)
            .where(
                col(self.table.owner_id) == owner,
                col(self.table.deleted).is_(False),
            )
            .order_by(col(self.table.created_at), col(self.table.id))
        )  # noqa: E712
        return tuple(record(row) for row in result.scalars())

    async def get(self, owner: int, id: str) -> PlaylistRecord | None:
        result = await self.uow.execute(
            select(self.table)
            .where(
                col(self.table.owner_id) == owner,
                col(self.table.id) == id,
                col(self.table.deleted).is_(False),
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )  # noqa: E712
        row = result.scalar_one_or_none()
        return record(row) if row is not None else None

    async def insert(self, value: PlaylistRecord, key: str) -> None:
        await super().create(
            PlaylistModel(
                id=value.id,
                owner_id=value.owner_id,
                request_key=key,
                title=value.title,
                creation_title=value.creation_title or value.title,
                created_at=datetime.now(timezone.utc).replace(tzinfo=None),
            )
        )

    async def save(self, value: PlaylistRecord) -> None:
        await self.uow.execute(
            update(self.table)
            .where(
                col(self.table.id) == value.id,
                col(self.table.owner_id) == value.owner_id,
            )
            .values(
                title=value.title,
                urls=list(value.urls),
                revision=value.revision,
                deleted=value.deleted,
            )
            .execution_options(synchronize_session=False)
        )
