from papilio.infra.db.repositories.backends.postgresql import (
    PGPersistenceRepository,
)
from papilio.utils.dates import utc_now
from sqlalchemy import select, update
from sqlmodel import col

from src.apps.telegram.connections.bots.domain.enums.registration import (
    BotRegistrationError,
    BotRegistrationStatus,
)
from src.apps.telegram.connections.bots.domain.models.registration import (
    BotRegistrationModel,
)
from src.apps.telegram.connections.bots.infra.pg.tables import (
    BotRegistrationTable,
)


class BotRegistrationRepository(PGPersistenceRepository[BotRegistrationModel]):
    table = BotRegistrationTable

    async def find_pending(
        self, id: int, status: BotRegistrationStatus
    ) -> BotRegistrationModel | None:
        """Read a registration that can still be processed.

        Args:
            id: Registration identity.
            status: Required source state.
        Returns:
            The candidate or None when missing or in a different state.
        """
        result = await self.get_one(
            col(self.table.id) == id, col(self.table.status) == status
        )
        return result

    async def lock_pending(
        self, id: int, status: BotRegistrationStatus
    ) -> BotRegistrationModel | None:
        """Lock one attempt until the owning transaction finishes.

        Args:
            id: Registration identity.
            status: Required source state.
        Returns:
            The locked attempt or None if unavailable in the required state.
        """
        stmt = (
            select(self.table)
            .where(col(self.table.id) == id, col(self.table.status) == status)
            .with_for_update()
        )
        result = await self.uow.execute(stmt)
        return result.scalar_one_or_none()

    async def finish(
        self,
        id: int,
        *,
        status: BotRegistrationStatus,
        bot_id: int | None,
        error_code: BotRegistrationError | None,
    ) -> None:
        """Record the outcome and clear the candidate credential.

        Args:
            id: Registration identity already locked by the caller.
            status: Destination state.
            bot_id: Local bot identity when confirmed.
            error_code: Safe error code for a failed attempt.
        Returns:
            None.
        """
        stmt = (
            update(self.table)
            .where(col(self.table.id) == id)
            .values(
                status=status,
                bot_id=bot_id,
                error_code=error_code,
                ciphertext=None,
                updated_at=utc_now(),
            )
        )
        await self.uow.execute(stmt)
