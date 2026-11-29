from datetime import datetime

from papilio.infra.db.repositories.backends.postgresql import (
    PGPersistenceRepository,
)
from papilio.utils.dates import utc_now
from sqlalchemy import select, update
from sqlmodel import col

from src.apps.telegram.appearance.emoji.domain.models.changes import (
    TelegramEmojiChangeModel,
)
from src.apps.telegram.appearance.emoji.domain.results.changes import (
    EmojiChange,
)
from src.apps.telegram.appearance.emoji.infra.pg.tables import (
    TelegramEmojiChangeTable,
)
from src.shared.messenger.changes import TelegramChangeStatus


class EmojiChangeRepository(PGPersistenceRepository[TelegramEmojiChangeModel]):
    table = TelegramEmojiChangeTable

    async def owned(self, bot_id: int, id: int) -> EmojiChange | None:
        """Read one change's progress without loading the uploaded image.

        Args:
            bot_id: Parent local bot ID.
            id: Local change ID.
        Returns:
            The matching progress, or None.
        """
        table = self.table
        stmt = select(col(table.id), col(table.name), col(table.status)).where(
            col(table.id) == id, col(table.bot_id) == bot_id
        )
        result = await self.uow.execute(stmt)
        row = result.one_or_none()
        return (
            None if row is None else EmojiChange(row.id, row.name, row.status)
        )

    async def claim(
        self,
        id: int,
        *,
        expected: TelegramChangeStatus,
        status: TelegramChangeStatus,
    ) -> TelegramEmojiChangeModel | None:
        """Atomically take one emoji change.

        Args:
            id: Local change ID.
            expected: Required source state.
            status: Destination state for the claim.
        Returns:
            The claimed row, or None if absent or already handled.
        """
        stmt = (
            update(self.table)
            .where(
                col(self.table.id) == id, col(self.table.status) == expected
            )
            .values(status=status, updated_at=utc_now())
            .returning(self.table)
        )
        result = await self.uow.execute(stmt)
        return result.scalar_one_or_none()

    async def finish(
        self,
        id: int,
        *,
        expected: TelegramChangeStatus,
        status: TelegramChangeStatus,
        stale_before: datetime | None = None,
    ) -> None:
        """Commit the observed outcome and release the stored image.

        Args:
            id: Local change ID.
            expected: Required source state.
            status: Observed terminal state.
            stale_before: Optional upper bound on the last change, in UTC.
        Returns:
            None. A stale or unmatched transition leaves the row untouched.
        """
        stmt = (
            update(self.table)
            .where(
                col(self.table.id) == id, col(self.table.status) == expected
            )
            .values(status=status, updated_at=utc_now(), image=None)
        )
        if stale_before is not None:
            stmt = stmt.where(col(self.table.updated_at) <= stale_before)
        await self.uow.execute(stmt)
