from datetime import datetime
from typing import Any, cast

from papilio.infra.db.repositories.backends.mysql import MySQLRepository
from sqlalchemy import select, update
from sqlalchemy.dialects.mysql import insert
from sqlalchemy.engine import CursorResult
from sqlmodel import col

from src.modules.source_auth.domain.changes import (
    CheckClaim,
    SessionImport,
    SessionUpdate,
)
from src.modules.source_auth.domain.models import SourceAccountModel
from src.modules.source_auth.domain.records import SessionRecord
from src.modules.source_auth.infra.tables import SourceAccountTable


def record(row: SourceAccountModel) -> SessionRecord:
    return SessionRecord(
        **{
            name: getattr(row, name)
            for name in SessionRecord.__dataclass_fields__
        }
    )


class AccountRepository(MySQLRepository[SourceAccountModel]):
    table = SourceAccountTable

    async def by_alias(
        self, provider: str, alias: str
    ) -> SessionRecord | None:
        result = await self.uow.execute(
            select(self.table)
            .where(
                col(self.table.provider) == provider,
                col(self.table.alias) == alias,
            )
            .execution_options(populate_existing=True)
        )
        row = result.scalar_one_or_none()
        return record(row) if row else None

    async def get(self, id: str, lock: bool = False) -> SessionRecord | None:
        statement = select(self.table).where(col(self.table.id) == id)
        if lock:
            statement = statement.with_for_update()
        result = await self.uow.execute(
            statement.execution_options(populate_existing=True)
        )
        row = result.scalar_one_or_none()
        return record(row) if row else None

    async def import_session(self, change: SessionImport) -> None:
        statement = insert(self.table).values(**change.model_dump(), version=1)
        fields = change.model_dump(
            exclude={"id", "provider", "alias", "created_at"}
        )
        await self.uow.execute(
            statement.on_duplicate_key_update(
                **fields,
                version=col(self.table.version) + 1,
            )
        )

    async def claim(self, id: str, version: int, change: CheckClaim) -> bool:
        result = await self.uow.execute(
            update(self.table)
            .where(
                col(self.table.id) == id,
                col(self.table.version) == version,
            )
            .values(**change.model_dump())
            .execution_options(synchronize_session=False)
        )
        return cast(CursorResult[Any], result).rowcount == 1

    async def change(
        self,
        id: str,
        version: int,
        change: SessionUpdate,
        check_token: str | None = None,
    ) -> bool:
        statement = update(self.table).where(
            col(self.table.id) == id,
            col(self.table.version) == version,
        )
        if check_token is not None:
            statement = statement.where(
                col(self.table.check_token) == check_token
            )
        result = await self.uow.execute(
            statement.values(**change.model_dump()).execution_options(
                synchronize_session=False
            )
        )
        return cast(CursorResult[Any], result).rowcount == 1

    async def due(
        self, now: datetime, statuses: tuple[str, ...], limit: int
    ) -> list[str]:
        result = await self.uow.execute(
            select(col(self.table.id))
            .where(
                col(self.table.status).in_(statuses),
                col(self.table.next_check_at) <= now,
            )
            .order_by(col(self.table.next_check_at))
            .limit(limit)
        )
        return list(result.scalars())
