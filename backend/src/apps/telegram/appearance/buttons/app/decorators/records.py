from collections.abc import Awaitable, Callable, Coroutine
from functools import wraps
from typing import Any, Concatenate

from papilio.infra.db.transaction import active_transaction

from ...domain.dtos.snapshots import TelegramButtonSettings
from ...domain.models.records import TelegramButtonModel
from ..interfaces.cache import ITelegramButtonCacheOwner


class cache:
    ttl = 60

    @staticmethod
    def by_bot[Owner: ITelegramButtonCacheOwner](
        read: Callable[[Owner, int], Awaitable[TelegramButtonSettings]],
    ) -> Callable[[Owner, int], Coroutine[Any, Any, TelegramButtonSettings]]:
        """Cache a bot’s button overrides as one bounded record."""

        @wraps(read)
        async def wrapped(self: Owner, bot_id: int) -> TelegramButtonSettings:
            if active_transaction() is not None:
                record = await read(self, bot_id)
            else:
                record = await self.cache.find(bot_id)
                if record is None:
                    record = await read(self, bot_id)
                    await self.cache.store(bot_id, record, cache.ttl)
            return record

        return wrapped


class forget:
    @staticmethod
    def one[Owner: ITelegramButtonCacheOwner, **P](
        write: Callable[Concatenate[Owner, P], Awaitable[TelegramButtonModel]],
    ) -> Callable[
        Concatenate[Owner, P], Coroutine[Any, Any, TelegramButtonModel]
    ]:
        """Evict the affected bot's button set after the write commits."""

        @wraps(write)
        async def wrapped(
            self: Owner, *args: P.args, **kwargs: P.kwargs
        ) -> TelegramButtonModel:
            nested = active_transaction() is not None
            record = await write(self, *args, **kwargs)
            if not nested:
                await self.cache.forget(record.bot_id)
            return record

        return wrapped
