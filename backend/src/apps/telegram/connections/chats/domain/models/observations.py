from dataclasses import dataclass
from datetime import datetime

from src.apps.core.users.profiles.domain.dtos.start import BotUserStart


@dataclass(frozen=True, slots=True)
class ChatInstallationObservation:
    bot_id: int
    chat_id: int
    observed_at: datetime
    update_id: int
    installer: BotUserStart | None
