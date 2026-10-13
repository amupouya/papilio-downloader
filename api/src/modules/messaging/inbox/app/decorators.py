from collections.abc import Awaitable, Callable
from functools import wraps
from types import CoroutineType
from typing import Any, Protocol

from src.modules.messaging.inbox.interfaces import IInbox


class Consumer(Protocol):
    inbox: IInbox
    inbox_token: str | None


def consume(group: str):
    def decorate[T: Consumer](
        operation: Callable[[T, str], Awaitable[None]],
    ) -> Callable[[T, str], CoroutineType[Any, Any, None]]:
        @wraps(operation)
        async def consumed(self: T, id: str) -> None:
            token = await self.inbox.begin(id, group)
            if token is None:
                return
            self.inbox_token = token
            try:
                await operation(self, id)
            except Exception:
                await self.inbox.retry(id, group, token)
                raise
            await self.inbox.finish(id, group, token)

        return consumed

    return decorate
