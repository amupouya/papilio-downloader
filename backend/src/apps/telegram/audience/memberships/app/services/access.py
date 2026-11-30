from collections.abc import Sequence
from datetime import timedelta

from papilio.infra.db.tools.decorators import transactional
from papilio.utils.dates import utc_now

from src.apps.telegram.audience.memberships.app.interfaces.records import (
    IMembershipRecords,
)
from src.apps.telegram.audience.memberships.app.services.refresh import (
    MembershipRefresh,
)
from src.apps.telegram.audience.memberships.domain.models.records import (
    TelegramMembershipModel,
)
from src.apps.telegram.audience.memberships.domain.results.access import (
    PromotionMembership,
)
from src.apps.telegram.audience.promotions.app.interfaces.records import (
    IPromotionReaderService,
)
from src.apps.telegram.audience.promotions.domain.models.records import (
    TelegramPromotionModel,
)


class TelegramMemberships:
    freshness = timedelta(minutes=5)

    def __init__(
        self,
        promotions: IPromotionReaderService,
        records: IMembershipRecords,
        refresh: MembershipRefresh,
    ) -> None:
        self.promotions = promotions
        self.records = records
        self.refresh = refresh

    async def check(
        self, bot_id: int, telegram_user_id: int, *, refresh: bool = False
    ) -> PromotionMembership:
        """Resolve current requirements from stored observations first.

        Args:
            bot_id: Bot declaring the promotion requirements.
            telegram_user_id: Authenticated Telegram user.
            refresh: Also recheck known non-members who may have just joined.
        Returns:
            Missing channels and whether any requirement could not be verified.
        """
        required, rows = await self.current(bot_id, telegram_user_id)
        now = utc_now()
        cutoff = now - self.freshness
        valid_from = {
            channel.id: max(cutoff, channel.active_since)
            for channel in required
        }
        known = {
            row.promotion_id: row.is_member
            for row in rows
            if row.observed_at >= valid_from[row.promotion_id]
        }
        checks = [
            channel
            for channel in required
            if channel.id not in known or (refresh and not known[channel.id])
        ]
        unconfirmed = False
        if checks:
            verified = await self.refresh.run(
                bot_id, telegram_user_id, checks, now
            )
            unconfirmed = len(verified) < len(checks)
            known.update(verified)
        missing = tuple(
            channel for channel in required if known.get(channel.id) is False
        )
        return PromotionMembership(missing=missing, unavailable=unconfirmed)

    @transactional
    async def current(
        self, bot_id: int, user_id: int
    ) -> tuple[
        Sequence[TelegramPromotionModel], Sequence[TelegramMembershipModel]
    ]:
        """Read channel settings and observations in a short transaction."""
        channels = await self.promotions.active(bot_id)
        rows = await self.records.find_by_promotions(
            [channel.id for channel in channels], user_id
        )
        return channels, rows
