from papilio.infra.db.uow import PGUnitOfWork
from sqlalchemy.dialects.postgresql import insert
from sqlmodel import col

from src.apps.telegram.appearance.content.domain.dtos.snapshots import (
    TelegramContentDefaults,
)
from src.apps.telegram.appearance.content.infra.pg.tables import (
    TelegramContentPresetTable,
)


async def seed_preset(
    unit: PGUnitOfWork, *, key: str, data: TelegramContentDefaults
) -> int:
    """Add a preset without replacing an existing preset or bot."""
    table = TelegramContentPresetTable
    stmt = (
        insert(table)
        .values(key=key, **data.model_dump(mode="json"))
        .on_conflict_do_nothing(index_elements=[col(table.key)])
        .returning(col(table.id))
    )
    result = await unit.execute(stmt)
    return int(result.scalar_one_or_none() is not None)
