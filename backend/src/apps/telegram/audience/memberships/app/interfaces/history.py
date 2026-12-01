"""Read current membership and transition history."""

from typing import Protocol

from papilio.schemas.results import PagedType

from src.apps.telegram.audience.memberships.domain.dtos.events import (
    MembershipHistoryPage,
)
from src.apps.telegram.audience.memberships.domain.models.db import (
    TelegramMembershipEventModel,
    TelegramMembershipModel,
)


class ITelegramMembershipHistory(Protocol):
    async def get(
        self, bot_id: int, promotion_id: int, telegram_user_id: int
    ) -> TelegramMembershipModel: ...

    async def list(
        self, bot_id: int, promotion_id: int, query: MembershipHistoryPage
    ) -> PagedType[TelegramMembershipEventModel]: ...
