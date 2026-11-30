from collections.abc import Awaitable, Callable, Coroutine
from functools import wraps
from typing import Any, Concatenate

from src.apps.telegram.appearance.settings.domain.models.db import (
    TelegramSettingModel,
)

from ..interfaces.cache import ITelegramSettingCacheOwner


class cache:
    ttl = 60

    @staticmethod
    def by_bot[Owner: ITelegramSettingCacheOwner](
        read: Callable[[Owner, int], Awaitable[TelegramSettingModel | None]],
    ) -> Callable[
        [Owner, int], Coroutine[Any, Any, TelegramSettingModel | None]
    ]:
        """Read through the profile cache."""

        @wraps(read)
        async def wrapped(
            self: Owner, bot_id: int
        ) -> TelegramSettingModel | None:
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
            record = await write(self, *args, **kwargs)
            await self.cache.forget(record.bot_id)
            return record

        return wrapped
