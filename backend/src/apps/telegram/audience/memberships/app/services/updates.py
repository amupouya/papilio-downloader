from papilio.infra.db.tools.decorators import transactional

from src.apps.telegram.audience.memberships.app.interfaces.memberships import (
    IMembershipEvents,
    IMembershipRecords,
)
from src.apps.telegram.audience.memberships.domain.dtos.events import (
    TelegramMembershipUpdate,
)
from src.apps.telegram.audience.memberships.domain.models.db import (
    TelegramMembershipEventModel,
    TelegramMembershipModel,
)
from src.apps.telegram.audience.promotions.app.interfaces.promotions import (
    IPromotionReaderService,
)


class TelegramMembershipUpdates:
    def __init__(
        self,
        promotions: IPromotionReaderService,
        records: IMembershipRecords,
        events: IMembershipEvents,
    ) -> None:
        self.promotions = promotions
        self.records = records
        self.events = events

    @transactional
    async def record(
        self, bot_id: int, data: TelegramMembershipUpdate
    ) -> None:
        """Advance the active observation and retain any transition together.

        Args:
            bot_id: Bot that received the authenticated update.
            data: Telegram channel, affected user and observed transition.
        Returns:
            None. Untracked, paused and pre-activation updates are ignored.
        """
        channel = await self.promotions.find_channel(bot_id, data.chat_id)
        if (
            channel is None
            or not channel.active
            or data.observed_at < channel.active_since
        ):
            return
        row = TelegramMembershipModel(
            promotion_id=channel.id,
            telegram_user_id=data.telegram_user_id,
            is_member=data.is_member,
            observed_at=data.observed_at,
            update_id=data.update_id,
        )
        await self.records.observe(row)
        if data.is_member != data.was_member:
            event = TelegramMembershipEventModel(
                promotion_id=channel.id,
                telegram_user_id=data.telegram_user_id,
                is_member=data.is_member,
                observed_at=data.observed_at,
                update_id=data.update_id,
            )
            await self.events.add(event)
