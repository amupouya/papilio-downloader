from aiogram import Bot, F, Router
from aiogram.enums import ChatMemberStatus, ChatType
from aiogram.types import (
    ChatMemberAdministrator,
    ChatMemberRestricted,
    ChatMemberUpdated,
)
from dishka.integrations.aiogram import FromDishka, inject

from src.apps.core.users.profiles.domain.dtos.start import BotUserStart
from src.apps.telegram.connections.chats.app.interfaces import (
    IChatInstallations,
)
from src.apps.telegram.connections.chats.domain.models.observations import (
    ChatInstallationObservation,
)


@inject
async def chat_installation(
    event: ChatMemberUpdated,
    bot: Bot,
    local_bot_id: int,
    update_id: int,
    connections: FromDishka[IChatInstallations],
) -> None:
    """Observe installations and current permissions from Telegram."""
    member = event.new_chat_member
    actor = event.from_user
    if event.chat.type == ChatType.CHANNEL:
        active = (
            isinstance(member, ChatMemberAdministrator)
            and member.can_post_messages is True
        )
    elif isinstance(member, ChatMemberRestricted):
        active = member.is_member
    else:
        active = member.status in {
            ChatMemberStatus.MEMBER,
            ChatMemberStatus.ADMINISTRATOR,
            ChatMemberStatus.CREATOR,
        }
    if member.user.id == bot.id and (not active or not actor.is_bot):
        installer = (
            BotUserStart(
                telegram_user_id=actor.id,
                first_name=actor.first_name,
                last_name=actor.last_name,
                username=actor.username,
            )
            if active
            else None
        )
        await connections.observe(
            ChatInstallationObservation(
                local_bot_id, event.chat.id, event.date, update_id, installer
            )
        )


class ChatInstallationRouter(Router):
    def __init__(self) -> None:
        super().__init__(name="papilio.telegram.chat-installations")
        self.my_chat_member.register(
            chat_installation,
            F.chat.type.in_(
                {ChatType.GROUP, ChatType.SUPERGROUP, ChatType.CHANNEL}
            ),
        )
