from datetime import datetime

from papilio.infra.db.repositories.backends.postgresql import (
    PGPersistenceRepository,
)
from papilio.utils.dates import utc_now
from sqlalchemy import update
from sqlmodel import col

from src.apps.telegram.connections.webhooks.domain.models.changes import (
    TelegramWebhookChangeModel,
)
from src.apps.telegram.connections.webhooks.infra.pg.tables import (
    TelegramWebhookChangeTable,
)
from src.shared.messenger.changes import TelegramChangeStatus


class WebhookChangeRepository(
    PGPersistenceRepository[TelegramWebhookChangeModel]
):
    table = TelegramWebhookChangeTable

    async def owned(
        self, bot_id: int, id: int
    ) -> TelegramWebhookChangeModel | None:
        """Read a change in its bot scope.

        Args:
            bot_id: Parent local bot ID.
            id: Local change ID.
        Returns:
            The matching change, or None.
        """
        result = await self.get_one(
            col(self.table.id) == id, col(self.table.bot_id) == bot_id
        )
        return result

    async def claim(
        self,
        id: int,
        *,
        expected: TelegramChangeStatus,
        status: TelegramChangeStatus,
    ) -> TelegramWebhookChangeModel | None:
        """Atomically take one webhook change.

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
        """Commit the observed outcome and wipe the stored secret.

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
            .values(
                status=status, updated_at=utc_now(), secret_ciphertext=None
            )
        )
        if stale_before is not None:
            stmt = stmt.where(col(self.table.updated_at) <= stale_before)
        await self.uow.execute(stmt)
