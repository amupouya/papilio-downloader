from collections.abc import Sequence

from papilio.infra.db.repositories.backends.postgresql import (
    PGPersistenceRepository,
)
from papilio.infra.db.tools.read import fetch_page
from papilio.schemas.results import PagedType
from pydantic_core import MISSING
from sqlalchemy import ColumnElement, case, func, select, update
from sqlalchemy.sql.elements import ColumnClause
from sqlmodel import col

from src.apps.telegram.audience.promotions.domain.dtos.records import (
    PromotionPatch,
)
from src.apps.telegram.audience.promotions.domain.models.records import (
    TelegramPromotionModel,
)
from src.apps.telegram.audience.promotions.infra.pg.tables import (
    TelegramPromotionTable,
)


class PromotionRepository(PGPersistenceRepository[TelegramPromotionModel]):
    table = TelegramPromotionTable

    async def page(
        self, bot_id: int, *, limit: int, offset: int
    ) -> PagedType[TelegramPromotionModel]:
        """Read one page of settings under the bot."""
        stmt = (
            select(self.table)
            .where(col(self.table.bot_id) == bot_id)
            .order_by(col(self.table.id))
        )
        result = await fetch_page(self.uow, stmt, limit=limit, offset=offset)
        return result

    async def owned(
        self, bot_id: int, id: int
    ) -> TelegramPromotionModel | None:
        """Read by local promotion ID and bot ownership."""
        result = await self.get_one(
            col(self.table.bot_id) == bot_id, col(self.table.id) == id
        )
        return result

    async def active(self, bot_id: int) -> Sequence[TelegramPromotionModel]:
        """Read all required channels in stable order."""
        stmt = (
            select(self.table)
            .where(
                col(self.table.bot_id) == bot_id,
                col(self.table.active).is_(True),
            )
            .order_by(col(self.table.id))
        )
        result = await self.uow.execute(stmt)
        return result.scalars().all()

    async def find_channel(
        self, bot_id: int, chat_id: int
    ) -> TelegramPromotionModel | None:
        """Look up the stable Telegram chat identity for this bot."""
        result = await self.get_one(
            col(self.table.bot_id) == bot_id,
            col(self.table.chat_id) == chat_id,
        )
        return result

    async def save(
        self, row: TelegramPromotionModel, *, data: PromotionPatch
    ) -> TelegramPromotionModel:
        """Refresh settings by channel identity without losing history."""
        columns = TelegramPromotionTable.__table__.c
        changes: dict[ColumnClause, ColumnElement] = {
            columns.updated_at: func.now()
        }
        updates = [columns.username, columns.title]
        if data.banner_url is not MISSING:
            updates.append(columns.banner_url)
        if data.active is not MISSING:
            updates.append(columns.active)
        if data.active is True:
            changes[columns.active_since] = case(
                (
                    columns.active.is_(False),
                    func.date_trunc("second", func.now()),
                ),
                else_=columns.active_since,
            )
        result = await self.upsert(
            row,
            conflict_columns=[columns.bot_id, columns.chat_id],
            update_columns=updates,
            changes=changes,
        )
        return result

    async def change(
        self, bot_id: int, id: int, data: PromotionPatch
    ) -> TelegramPromotionModel | None:
        """Update exactly the named bot's promotion."""
        changes = data.to_row()
        if data.active is True:
            changes["active_since"] = case(
                (
                    col(self.table.active).is_(False),
                    func.date_trunc("second", func.now()),
                ),
                else_=col(self.table.active_since),
            )
        stmt = (
            update(self.table)
            .where(col(self.table.bot_id) == bot_id, col(self.table.id) == id)
            .values(**changes, updated_at=func.now())
            .returning(self.table)
            .execution_options(populate_existing=True)
        )
        result = await self.uow.execute(stmt)
        return result.scalar_one_or_none()
