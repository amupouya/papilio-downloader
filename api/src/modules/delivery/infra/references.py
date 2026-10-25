from datetime import datetime

from papilio.infra.db.repositories.backends.mysql import MySQLRepository
from sqlalchemy import func, or_, select, update
from sqlalchemy.dialects.mysql import insert
from sqlmodel import col

from src.modules.delivery.domain.models import TelegramFileModel
from src.modules.delivery.infra.tables import TelegramFileTable
from src.modules.downloads.infra.tables import DownloadJobTable


class TelegramFileRepository(MySQLRepository[TelegramFileModel]):
    """Delivery read shape joins committed download receipts for authorization.

    Download rows are read only; mutations belong to the downloads capability.
    """

    table = TelegramFileTable

    async def available(
        self,
        owner: int,
        origin: str,
        profile: str,
        bot: int,
        since: datetime,
        max_bytes: int,
        public_only: bool = False,
    ) -> bool:
        t = self.table
        statement = (
            select(col(t.job_id))
            .join(DownloadJobTable, col(t.job_id) == col(DownloadJobTable.id))
            .where(
                col(t.origin_key) == origin,
                col(t.profile) == profile,
                col(t.bot_id) == bot,
                col(t.valid).is_(True),
                ~func.lower(col(t.filename)).like("%.m3u8"),
                ~func.lower(col(t.filename)).like("%.mpd"),
                col(t.created_at) >= since,
                col(t.public).is_(True)
                if public_only
                else or_(col(t.owner_id) == owner, col(t.public).is_(True)),
                col(DownloadJobTable.status) == "completed",
                col(DownloadJobTable.receipt) > 0,
            )
            .group_by(col(t.job_id))
            .having(
                func.count() == func.max(col(t.total_items)),
                func.min(col(t.total_items)) == func.max(col(t.total_items)),
                func.count() <= 50,
                func.min(col(t.bytes)) > 0,
                func.sum(col(t.bytes)) <= max_bytes,
                func.min(col(t.item_index))
                == func.if_(func.count() == 1, -1, 0),
                func.max(col(t.item_index))
                == func.if_(func.count() == 1, -1, func.count() - 1),
            )
            .limit(1)
        )
        result = await self.uow.execute(statement)
        return result.scalar_one_or_none() is not None

    async def find(
        self, owner: int, origin: str, profile: str, bot: int, since: datetime
    ) -> tuple[TelegramFileModel, ...]:
        t = self.table
        eligible = (
            col(t.origin_key) == origin,
            col(t.profile) == profile,
            col(t.bot_id) == bot,
            col(t.valid).is_(True),
            ~func.lower(col(t.filename)).like("%.m3u8"),
            ~func.lower(col(t.filename)).like("%.mpd"),
            col(t.created_at) >= since,
            or_(col(t.owner_id) == owner, col(t.public).is_(True)),
            col(DownloadJobTable.status) == "completed",
            col(DownloadJobTable.receipt) > 0,
        )
        latest = (
            await self.uow.execute(
                select(col(t.job_id))
                .join(
                    DownloadJobTable, col(t.job_id) == col(DownloadJobTable.id)
                )
                .where(*eligible)
                .order_by(col(t.created_at).desc(), col(t.id))
                .limit(1)
            )
        ).scalar_one_or_none()
        if latest is None:
            return ()
        rows = (
            await self.uow.execute(
                select(t)
                .join(
                    DownloadJobTable, col(t.job_id) == col(DownloadJobTable.id)
                )
                .where(*eligible, col(t.job_id) == latest)
                .order_by(col(t.item_index))
                .limit(51)
            )
        ).scalars()
        return tuple(
            TelegramFileModel.model_validate(r.model_dump()) for r in rows
        )

    async def remember(self, row: TelegramFileModel) -> None:
        statement = insert(self.table).values(**row.model_dump())
        await self.uow.execute(
            statement.on_duplicate_key_update(id=statement.inserted.id)
        )

    async def invalidate(self, file_id: str, bot: int) -> None:
        await self.uow.execute(
            update(self.table)
            .where(
                col(self.table.file_id) == file_id,
                col(self.table.bot_id) == bot,
            )
            .values(valid=False)
        )
