from aiogram.enums import ChatMemberStatus
from aiogram.types import ChatMemberUnion, ChatMemberUpdated

from src.apps.telegram.audience.memberships.domain.dtos.events import (
    TelegramMembershipUpdate,
)


class MembershipMapper:
    @staticmethod
    def present(member: ChatMemberUnion) -> bool:
        """Interpret Telegram statuses, including restricted members."""
        return (
            member.is_member
            if member.status == ChatMemberStatus.RESTRICTED
            else member.status
            in (
                ChatMemberStatus.CREATOR,
                ChatMemberStatus.ADMINISTRATOR,
                ChatMemberStatus.MEMBER,
            )
        )

    @classmethod
    def update(
        cls, event: ChatMemberUpdated, update_id: int
    ) -> TelegramMembershipUpdate:
        """Map one channel update to the affected member, not the actor."""
        return TelegramMembershipUpdate(
            chat_id=event.chat.id,
            telegram_user_id=event.new_chat_member.user.id,
            was_member=cls.present(event.old_chat_member),
            is_member=cls.present(event.new_chat_member),
            observed_at=event.date,
            update_id=update_id,
        )
