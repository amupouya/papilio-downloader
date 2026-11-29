from datetime import datetime

from papilio.schemas.outputs import BaseOutput


class MembershipOutput(BaseOutput):
    telegram_user_id: int
    is_member: bool
    observed_at: datetime


class MembershipEventOutput(MembershipOutput):
    id: int
    update_id: int
