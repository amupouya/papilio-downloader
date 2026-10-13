from collections.abc import Awaitable, Callable
from functools import wraps
from typing import Protocol, cast

from papilio.infra.db.transaction import active_transaction

from downloader_contracts.messaging import Message
from src.modules.messaging.outbox.interfaces import IOutbox


class HasOutbox(Protocol):
    outbox: IOutbox


def stage_message[**P, R](select: Callable[[R], Message | None]):
    def decorate(
        operation: Callable[P, Awaitable[R]],
    ) -> Callable[P, Awaitable[R]]:
        @wraps(operation)
        async def staged(*args: P.args, **kwargs: P.kwargs) -> R:
            if active_transaction() is None:
                raise RuntimeError(
                    "Outbox staging requires @transactional outside it"
                )
            result = await operation(*args, **kwargs)
            message = select(result)
            if message is not None:
                await cast(HasOutbox, args[0]).outbox.add((message,))
            return result

        return staged

    return decorate


def publish_message[**P, R](select: Callable[[R], Message | None]):
    def decorate(
        operation: Callable[P, Awaitable[R]],
    ) -> Callable[P, Awaitable[R]]:
        @wraps(operation)
        async def published(*args: P.args, **kwargs: P.kwargs) -> R:
            result = await operation(*args, **kwargs)
            message = select(result)
            if message is not None and active_transaction() is None:
                await cast(HasOutbox, args[0]).outbox.publish(message.id)
            return result

        return published

    return decorate
