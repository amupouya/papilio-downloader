"""Record membership updates from Telegram."""

from typing import Protocol

from src.apps.telegram.audience.memberships.domain.dtos.events import (
    TelegramMembershipUpdate,
)


class ITelegramMembershipUpdates(Protocol):
    async def record(
        self, bot_id: int, data: TelegramMembershipUpdate
    ) -> None: ...
