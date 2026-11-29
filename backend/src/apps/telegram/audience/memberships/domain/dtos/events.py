from dataclasses import dataclass
from datetime import datetime

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import IdType, PageType, PerPageType


@dataclass(frozen=True, slots=True)
class TelegramMembershipUpdate:
    chat_id: int
    telegram_user_id: int
    is_member: bool
    was_member: bool
    observed_at: datetime
    update_id: int


class MembershipHistoryPage(BaseDTO):
    page: PageType = 1
    per_page: PerPageType = 20
    telegram_user_id: IdType | None = None
