from datetime import datetime

from papilio.infra.db.repositories.backends.mysql import MySQLRepository
from sqlalchemy import delete, select
from sqlalchemy.dialects.mysql import insert
from sqlmodel import col

from src.modules.discovery.domain.models import SearchPageModel
from src.modules.discovery.infra.tables import SearchPageTable


class SearchPageRepository(MySQLRepository[SearchPageModel]):
    table = SearchPageTable

    async def cached(
        self, owner: int, key: str, now: datetime
    ) -> SearchPageModel | None:
        result = await self.uow.execute(
            select(self.table)
            .where(
                col(self.table.owner_id) == owner,
                col(self.table.query_key) == key,
                col(self.table.previous_id).is_(None),
                col(self.table.created_at) > now,
            )
            .order_by(col(self.table.created_at).desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def get(
        self, owner: int, id: str, now: datetime
    ) -> SearchPageModel | None:
        result = await self.uow.execute(
            select(self.table).where(
                col(self.table.id) == id,
                col(self.table.owner_id) == owner,
                col(self.table.expires_at) > now,
            )
        )
        return result.scalar_one_or_none()

    async def child(self, owner: int, previous: str) -> SearchPageModel | None:
        result = await self.uow.execute(
            select(self.table).where(
                col(self.table.owner_id) == owner,
                col(self.table.previous_id) == previous,
            )
        )
        return result.scalar_one_or_none()

    async def save(self, page: SearchPageModel) -> SearchPageModel:
        statement = insert(self.table).values(**page.model_dump())
        await self.uow.execute(
            statement.on_duplicate_key_update(id=col(self.table.id))
        )
        if page.previous_id:
            saved = await self.child(page.owner_id, page.previous_id)
        else:
            saved = page
        if saved is None:
            raise ValueError("search_unavailable")
        return saved

    async def prune(self, before: datetime) -> None:
        await self.uow.execute(
            delete(self.table)
            .where(col(self.table.expires_at) < before)
            .with_dialect_options(mysql_limit=100)
            .execution_options(synchronize_session=False)
        )
