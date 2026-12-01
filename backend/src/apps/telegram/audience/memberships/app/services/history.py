from papilio.schemas.results import PagedType
from papilio.tools.checks import Checks

from src.apps.telegram.audience.memberships.app.interfaces.memberships import (
    IMembershipEvents,
    IMembershipRecords,
)
from src.apps.telegram.audience.memberships.domain.dtos.events import (
    MembershipHistoryPage,
)
from src.apps.telegram.audience.memberships.domain.models.db import (
    TelegramMembershipEventModel,
    TelegramMembershipModel,
)
from src.apps.telegram.audience.promotions.app.interfaces.promotions import (
    IPromotionReaderService,
)


class TelegramMembershipHistory(Checks[TelegramMembershipModel]):
    entity = "telegram_membership"

    def __init__(
        self,
        promotions: IPromotionReaderService,
        records: IMembershipRecords,
        events: IMembershipEvents,
    ) -> None:
        self.promotions = promotions
        self.records = records
        self.events = events

    async def get(
        self, bot_id: int, promotion_id: int, telegram_user_id: int
    ) -> TelegramMembershipModel:
        """Read the last observation for one bot, channel and user."""
        await self.promotions.get(bot_id, promotion_id)
        row = await self.records.find(promotion_id, telegram_user_id)
        return self._check_for_existence(
            "telegram_user_id", telegram_user_id, row
        )

    async def list(
        self, bot_id: int, promotion_id: int, query: MembershipHistoryPage
    ) -> PagedType[TelegramMembershipEventModel]:
        """Page through observed joins and leaves for the selected channel."""
        await self.promotions.get(bot_id, promotion_id)
        result = await self.events.page(
            promotion_id,
            telegram_user_id=query.telegram_user_id,
            limit=query.per_page,
            offset=(query.page - 1) * query.per_page,
        )
        return result
