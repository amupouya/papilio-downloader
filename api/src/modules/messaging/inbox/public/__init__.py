from src.modules.messaging.inbox.app.decorators import (
    consume,
    current_attempt_token,
)
from src.modules.messaging.inbox.interfaces import IInbox

__all__ = ["IInbox", "consume", "current_attempt_token"]
