from papilio.schemas.outputs import BaseOutput

from src.apps.telegram.bots.domain.enums.registration import (
    BotRegistrationError,
    BotRegistrationStatus,
)


class BotRegistrationOutput(BaseOutput):
    id: int
    status: BotRegistrationStatus
    bot_id: int | None
    error_code: BotRegistrationError | None
