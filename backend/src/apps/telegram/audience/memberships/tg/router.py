from aiogram import F, Router
from aiogram.enums import ChatType
from aiogram.types import ChatMemberUpdated
from dishka.integrations.aiogram import FromDishka, inject

from src.apps.telegram.audience.memberships.app.interfaces.memberships import (
    ITelegramMembershipUpdates,
)
from src.apps.telegram.audience.memberships.infra.aiogram.mappers import (
    MembershipMapper,
)


@inject
async def record_membership(
    event: ChatMemberUpdated,
    local_bot_id: int,
    update_id: int,
    memberships: FromDishka[ITelegramMembershipUpdates],
) -> None:
    """Ingest an authenticated channel membership update."""
    await memberships.record(
        local_bot_id, MembershipMapper.update(event, update_id)
    )


class TelegramMembershipRouter(Router):
    def __init__(self) -> None:
        super().__init__(name="papilio.memberships")
        self.chat_member.register(
            record_membership, F.chat.type == ChatType.CHANNEL
        )
