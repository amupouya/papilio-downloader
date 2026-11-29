from collections.abc import Sequence
from typing import Protocol

from papilio.schemas.results import PagedType

from src.apps.telegram.audience.memberships.domain.dtos.events import (
    MembershipHistoryPage,
    TelegramMembershipUpdate,
)
from src.apps.telegram.audience.memberships.domain.models.records import (
    TelegramMembershipEventModel,
    TelegramMembershipModel,
)
from src.apps.telegram.audience.memberships.domain.results.access import (
    PromotionMembership,
)
from src.apps.telegram.connections.bots.domain.results.accounts import (
    TelegramBotAccess,
)


class ITelegramMemberships(Protocol):
    async def check(
        self, bot_id: int, telegram_user_id: int, *, refresh: bool = False
    ) -> PromotionMembership: ...


class ITelegramMembershipUpdates(Protocol):
    async def record(
        self, bot_id: int, data: TelegramMembershipUpdate
    ) -> None: ...


class ITelegramMembershipHistory(Protocol):
    async def get(
        self, bot_id: int, promotion_id: int, telegram_user_id: int
    ) -> TelegramMembershipModel: ...

    async def list(
        self, bot_id: int, promotion_id: int, query: MembershipHistoryPage
    ) -> PagedType[TelegramMembershipEventModel]: ...


class IMembershipRecords(Protocol):
    async def find(
        self, promotion_id: int, telegram_user_id: int
    ) -> TelegramMembershipModel | None: ...

    async def find_by_promotions(
        self, promotion_ids: Sequence[int], telegram_user_id: int
    ) -> Sequence[TelegramMembershipModel]: ...

    async def observe(self, row: TelegramMembershipModel) -> None: ...

    async def observe_many(
        self, rows: Sequence[TelegramMembershipModel]
    ) -> None: ...


class IMembershipEvents(Protocol):
    async def add(self, event: TelegramMembershipEventModel) -> None: ...

    async def page(
        self,
        promotion_id: int,
        *,
        telegram_user_id: int | None,
        limit: int,
        offset: int,
    ) -> PagedType[TelegramMembershipEventModel]: ...


class IMembershipGateway(Protocol):
    async def is_member(
        self, access: TelegramBotAccess, chat_id: int, telegram_user_id: int
    ) -> bool | None:
        """Return None if Telegram did not supply a reliable answer."""
        ...
