from datetime import datetime

from papilio.schemas.outputs import BaseOutput


class TelegramSettingOutput(BaseOutput):
    id: int
    name: str
    description: str | None
    mini_app_url: str | None
    delete_after_save: bool
    created_at: datetime
    updated_at: datetime
