from collections.abc import Awaitable, Callable, Coroutine
from functools import wraps
from typing import Any, Concatenate

from src.apps.telegram.appearance.miniapp.domain.models.db import (
    MiniAppAppearanceModel,
)

from ..interfaces.cache import IMiniAppAppearanceCacheOwner


class cache:
    ttl = 60

    @staticmethod
    def by_bot[Owner: IMiniAppAppearanceCacheOwner](
        read: Callable[[Owner, int], Awaitable[MiniAppAppearanceModel | None]],
    ) -> Callable[
        [Owner, int], Coroutine[Any, Any, MiniAppAppearanceModel | None]
    ]:
        """Cache saved branding outside an application transaction."""

        @wraps(read)
        async def wrapped(
            self: Owner, bot_id: int
        ) -> MiniAppAppearanceModel | None:
            record = await self.cache.find(bot_id)
            if record is None:
                record = await read(self, bot_id)
                if record is not None:
                    await self.cache.store(bot_id, record, cache.ttl)
            return record

        return wrapped


class forget:
    @staticmethod
    def one[Owner: IMiniAppAppearanceCacheOwner, **P](
        write: Callable[
            Concatenate[Owner, P], Awaitable[MiniAppAppearanceModel]
        ],
    ) -> Callable[
        Concatenate[Owner, P], Coroutine[Any, Any, MiniAppAppearanceModel]
    ]:
        """Evict the committed branding without changing the write result."""

        @wraps(write)
        async def wrapped(
            self: Owner, *args: P.args, **kwargs: P.kwargs
        ) -> MiniAppAppearanceModel:
            record = await write(self, *args, **kwargs)
            await self.cache.forget(record.id)
            return record

        return wrapped
