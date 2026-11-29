from collections.abc import Sequence

from papilio.infra.db.tools.decorators import transactional

from src.apps.telegram.audience.memberships.app.interfaces.records import (
    IMembershipRecords,
)
from src.apps.telegram.audience.memberships.domain.models.records import (
    TelegramMembershipModel,
)


class MembershipRecords:
    def __init__(self, records: IMembershipRecords) -> None:
        self.records = records

    @transactional
    async def verify(
        self, user_id: int, rows: Sequence[TelegramMembershipModel]
    ) -> Sequence[TelegramMembershipModel]:
        """Store probes and read back the observations that won ordering.

        Args:
            user_id: Telegram user verified by all probes.
            rows: Verified observations for distinct promotion identities.
        Returns:
            Current rows, including any newer updates that won over a probe.
        """
        await self.records.observe_many(rows)
        updated = await self.records.find_by_promotions(
            [row.promotion_id for row in rows], user_id
        )
        return updated
