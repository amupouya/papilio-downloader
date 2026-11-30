from collections.abc import Awaitable, Callable, Coroutine
from functools import wraps
from typing import Any, Concatenate

from papilio.infra.db.transaction import active_transaction

from ...domain.models.records import TelegramSettingModel
from ..interfaces.cache import ITelegramSettingCacheOwner


class cache:
    ttl = 60

    @staticmethod
    def by_bot[Owner: ITelegramSettingCacheOwner](
        read: Callable[[Owner, int], Awaitable[TelegramSettingModel | None]],
    ) -> Callable[
        [Owner, int], Coroutine[Any, Any, TelegramSettingModel | None]
    ]:
        """Read through Redis only outside a database transaction."""

        @wraps(read)
        async def wrapped(
            self: Owner, bot_id: int
        ) -> TelegramSettingModel | None:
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
    def one[Owner: ITelegramSettingCacheOwner, **P](
        write: Callable[
            Concatenate[Owner, P], Awaitable[TelegramSettingModel]
        ],
    ) -> Callable[
        Concatenate[Owner, P], Coroutine[Any, Any, TelegramSettingModel]
    ]:
        """Forget the profile after a standalone write commits."""

        @wraps(write)
        async def wrapped(
            self: Owner, *args: P.args, **kwargs: P.kwargs
        ) -> TelegramSettingModel:
            nested = active_transaction() is not None
            record = await write(self, *args, **kwargs)
            if not nested:
                await self.cache.forget(record.bot_id)
            return record

        return wrapped
