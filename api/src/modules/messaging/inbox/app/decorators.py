from collections.abc import Awaitable, Callable
from contextvars import ContextVar
from functools import wraps
from types import CoroutineType
from typing import Any, Protocol

from src.modules.messaging.inbox.interfaces import IInbox


class Consumer(Protocol):
    inbox: IInbox


_attempt_token: ContextVar[str | None] = ContextVar(
    "papilio_inbox_attempt_token", default=None
)


def current_attempt_token() -> str | None:
    return _attempt_token.get()


def consume(group: str):
    def decorate[T: Consumer](
        operation: Callable[[T, str], Awaitable[None]],
    ) -> Callable[[T, str], CoroutineType[Any, Any, None]]:
        @wraps(operation)
        async def consumed(self: T, id: str) -> None:
            token = await self.inbox.begin(id, group)
            if token is None:
                return
            context_token = _attempt_token.set(token)
            try:
                await operation(self, id)
            except Exception:
                await self.inbox.retry(id, group, token)
                raise
            else:
                await self.inbox.finish(id, group, token)
            finally:
                _attempt_token.reset(context_token)

        return consumed

    return decorate
