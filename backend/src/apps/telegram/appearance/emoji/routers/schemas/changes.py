from papilio.schemas.outputs import BaseOutput

from src.shared.messenger.changes import TelegramChangeStatus


class EmojiChangeOutput(BaseOutput):
    id: int
    name: str
    status: TelegramChangeStatus
