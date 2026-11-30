"""Read-through and post-commit invalidation for bot content."""

from collections.abc import Awaitable, Callable, Coroutine
from functools import wraps
from typing import Any, Concatenate

from papilio.infra.db.transaction import active_transaction

from ...domain.dtos.snapshots import TelegramContentSnapshot
from ..interfaces.cache import ITelegramContentCacheOwner


class cache:
    ttl = 60

    @staticmethod
    def by_bot[Owner: ITelegramContentCacheOwner](
        read: Callable[
            [Owner, int], Awaitable[TelegramContentSnapshot | None]
        ],
    ) -> Callable[
        [Owner, int], Coroutine[Any, Any, TelegramContentSnapshot | None]
    ]:
        """Read through Redis only outside an application transaction."""

        @wraps(read)
        async def wrapped(
            self: Owner, bot_id: int
        ) -> TelegramContentSnapshot | None:
            if active_transaction() is not None:
                record = await read(self, bot_id)
            else:
                record = await self.cache.find(bot_id)
                if record is None:
                    record = await read(self, bot_id)
                    if record is not None:
                        await self.cache.store(bot_id, record, cache.ttl)
            return record

        return wrapped


class forget:
    @staticmethod
    def one[Owner: ITelegramContentCacheOwner, **P](
        write: Callable[
            Concatenate[Owner, int, P], Awaitable[TelegramContentSnapshot]
        ],
    ) -> Callable[
        Concatenate[Owner, int, P],
        Coroutine[Any, Any, TelegramContentSnapshot],
    ]:
        """Evict the changed bot only after its standalone write commits."""

        @wraps(write)
        async def wrapped(
            self: Owner, bot_id: int, *args: P.args, **kwargs: P.kwargs
        ) -> TelegramContentSnapshot:
            nested = active_transaction() is not None
            record = await write(self, bot_id, *args, **kwargs)
            if not nested:
                await self.cache.forget(bot_id)
            return record

        return wrapped
