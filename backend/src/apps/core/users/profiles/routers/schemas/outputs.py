"""Administrator-facing bot profile details."""

from datetime import datetime

from papilio.schemas.outputs import BaseOutput


class UserProfileOutput(BaseOutput):
    id: int
    telegram_user_id: int
    first_name: str
    last_name: str | None
    username: str | None
    created_at: datetime
    last_started_at: datetime | None
