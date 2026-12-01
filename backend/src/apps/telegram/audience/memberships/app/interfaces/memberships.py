from typing import Protocol

from src.apps.telegram.audience.memberships.domain.models.access import (
    PromotionMembership,
)


class ITelegramMemberships(Protocol):
    async def check(
        self, bot_id: int, telegram_user_id: int, *, refresh: bool = False
    ) -> PromotionMembership: ...
