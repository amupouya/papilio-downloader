from papilio.infra.db.uow import PGUnitOfWork
from sqlalchemy.dialects.postgresql import insert
from sqlmodel import col

from scripts.seed.telegram.data import WelcomeSeed
from src.apps.telegram.appearance.content.infra.pg.tables import (
    TelegramContentPresetTable,
)


async def seed_welcome(unit: PGUnitOfWork, *, data: WelcomeSeed) -> int:
    """Add the welcome preset without replacing an existing preset or bot."""
    table = TelegramContentPresetTable
    stmt = (
        insert(table)
        .values(key="welcome", texts=data.model_dump())
        .on_conflict_do_nothing(index_elements=[col(table.key)])
        .returning(col(table.id))
    )
    result = await unit.execute(stmt)
    return int(result.scalar_one_or_none() is not None)
