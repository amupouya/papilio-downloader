from collections.abc import Awaitable, Callable, Coroutine
from functools import wraps
from typing import Any, Concatenate

from papilio.infra.db.transaction import active_transaction

from ...domain.models.records import UserSettingsModel
from ..interfaces.cache import IUserSettingsCacheOwner


class cache:
    ttl = 60

    @staticmethod
    def by_profile[Owner: IUserSettingsCacheOwner](
        read: Callable[[Owner, int], Awaitable[UserSettingsModel]],
    ) -> Callable[[Owner, int], Coroutine[Any, Any, UserSettingsModel]]:
        """Read through Redis only outside a database transaction."""

        @wraps(read)
        async def wrapped(self: Owner, profile_id: int) -> UserSettingsModel:
            if active_transaction() is not None:
                record = await read(self, profile_id)
            else:
                record = await self.cache.find(profile_id)
                if record is None:
                    record = await read(self, profile_id)
                    await self.cache.store(profile_id, record, cache.ttl)
            return record

        return wrapped


class forget:
    @staticmethod
    def one[Owner: IUserSettingsCacheOwner, **P](
        write: Callable[Concatenate[Owner, P], Awaitable[UserSettingsModel]],
    ) -> Callable[
        Concatenate[Owner, P], Coroutine[Any, Any, UserSettingsModel]
    ]:
        """Forget the profile after a standalone write commits."""

        @wraps(write)
        async def wrapped(
            self: Owner, *args: P.args, **kwargs: P.kwargs
        ) -> UserSettingsModel:
            nested = active_transaction() is not None
            record = await write(self, *args, **kwargs)
            if not nested:
                await self.cache.forget(record.id)
            return record

        return wrapped
