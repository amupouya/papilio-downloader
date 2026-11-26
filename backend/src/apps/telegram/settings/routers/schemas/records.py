from datetime import datetime

from papilio.schemas.outputs import BaseOutput


class TelegramSettingOutput(BaseOutput):
    id: int
    name: str
    description: str | None
    mini_app_url: str | None
    created_at: datetime
    updated_at: datetime
