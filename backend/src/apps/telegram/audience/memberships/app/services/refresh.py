from asyncio import gather
from collections.abc import Sequence
from datetime import datetime

from src.apps.telegram.audience.memberships.app.interfaces.gateways import (
    IMembershipGateway,
)
from src.apps.telegram.audience.memberships.app.services.verification import (
    MembershipVerificationService,
)
from src.apps.telegram.audience.memberships.domain.models.db import (
    TelegramMembershipModel,
)
from src.apps.telegram.audience.promotions.domain.models.db import (
    TelegramPromotionModel,
)
from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramBots,
)


class MembershipRefresh:
    def __init__(
        self,
        bots: ITelegramBots,
        gateway: IMembershipGateway,
        snapshots: MembershipVerificationService,
    ) -> None:
        self.bots = bots
        self.gateway = gateway
        self.snapshots = snapshots

    async def run(
        self,
        bot_id: int,
        user_id: int,
        channels: Sequence[TelegramPromotionModel],
        started_at: datetime,
    ) -> dict[int, bool]:
        """Probe in parallel without replacing newer observations.

        Args:
            bot_id: Bot with access to the requested channels.
            user_id: Telegram identity whose membership is being checked.
            channels: Relevant configured channels with distinct identities.
            started_at: Time the refresh began, before making network calls.
        Returns:
            Current status by local channel ID. Missing keys were unconfirmed.
        """
        access = await self.bots.access(bot_id)
        outcomes = await gather(
            *(
                self.gateway.is_member(access, it.chat_id, user_id)
                for it in channels
            )
        )
        rows = [
            TelegramMembershipModel(
                promotion_id=channel.id,
                telegram_user_id=user_id,
                is_member=outcome,
                observed_at=started_at.replace(microsecond=0),
            )
            for channel, outcome in zip(channels, outcomes, strict=True)
            if outcome is not None
        ]
        updated = await self.snapshots.verify(user_id, rows) if rows else ()
        return {row.promotion_id: row.is_member for row in updated}
