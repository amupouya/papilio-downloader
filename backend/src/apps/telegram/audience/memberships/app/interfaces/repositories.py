"""Store current membership observations and transition events."""

from collections.abc import Sequence
from typing import Protocol

from papilio.schemas.results import PagedType

from src.apps.telegram.audience.memberships.domain.models.db import (
    TelegramMembershipEventModel,
    TelegramMembershipModel,
)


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
