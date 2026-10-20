from datetime import datetime
from typing import Any, cast

from papilio.infra.db.repositories.backends.mysql import MySQLRepository
from sqlalchemy import select, update
from sqlalchemy.dialects.mysql import insert
from sqlalchemy.engine import CursorResult
from sqlmodel import col

from src.modules.messaging.inbox.domain.models import InboxModel
from src.modules.messaging.inbox.infra.tables import InboxTable


class InboxRepository(MySQLRepository[InboxModel]):
    table = InboxTable

    async def owns(self, id: str, group: str, token: str) -> bool:
        result = await self.uow.execute(
            select(col(self.table.token))
            .where(
                col(self.table.message_id) == id,
                col(self.table.group_name) == group,
                col(self.table.completed).is_(False),
            )
            .with_for_update()
        )
        return result.scalar_one_or_none() == token

    async def claim(
        self, id: str, group: str, token: str, now: datetime, until: datetime
    ) -> bool:
        statement = insert(self.table).values(
            message_id=id,
            group_name=group,
            token=token,
            completed=False,
            lease_until=now.replace(microsecond=0),
        )
        await self.uow.execute(
            statement.on_duplicate_key_update(
                message_id=statement.inserted.message_id
            )
        )
        result = await self.uow.execute(
            select(self.table)
            .where(
                col(self.table.message_id) == id,
                col(self.table.group_name) == group,
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        row = result.scalar_one()
        if row.completed or row.lease_until > now:
            return False
        await self.uow.execute(
            update(self.table)
            .where(
                col(self.table.message_id) == id,
                col(self.table.group_name) == group,
            )
            .values(token=token, lease_until=until)
            .execution_options(synchronize_session=False)
        )
        return True

    async def finish(
        self, id: str, group: str, token: str, completed: bool, until: datetime
    ) -> bool:
        result = await self.uow.execute(
            update(self.table)
            .where(
                col(self.table.message_id) == id,
                col(self.table.group_name) == group,
                col(self.table.token) == token,
                col(self.table.completed).is_(False),
            )
            .values(completed=completed, lease_until=until)
            .execution_options(synchronize_session=False)
        )
        return cast(CursorResult[Any], result).rowcount == 1

    async def extend(
        self, id: str, group: str, token: str, until: datetime
    ) -> bool:
        result = await self.uow.execute(
            update(self.table)
            .where(
                col(self.table.message_id) == id,
                col(self.table.group_name) == group,
                col(self.table.token) == token,
                col(self.table.completed).is_(False),
            )
            .values(lease_until=until)
            .execution_options(synchronize_session=False)
        )
        return cast(CursorResult[Any], result).rowcount == 1
