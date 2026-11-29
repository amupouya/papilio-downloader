from papilio.schemas.outputs import BaseOutput

from src.shared.messenger.changes import TelegramChangeStatus


class WebhookChangeOutput(BaseOutput):
    id: int
    status: TelegramChangeStatus
