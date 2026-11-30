from typing import Protocol

from ...domain.dtos.snapshots import TelegramButtonSettings


class ITelegramButtonCache(Protocol):
    async def find(self, bot_id: int, /) -> TelegramButtonSettings | None: ...

    async def store(
        self, bot_id: int, /, record: TelegramButtonSettings, ttl: int
    ) -> None: ...

    async def forget(self, bot_id: int, /) -> None: ...


class ITelegramButtonCacheOwner(Protocol):
    @property
    def cache(self) -> ITelegramButtonCache: ...
