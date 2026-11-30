from typing import Protocol

from ...domain.dtos.snapshots import TelegramContentSnapshot


class ITelegramContentCache(Protocol):
    async def find(self, bot_id: int, /) -> TelegramContentSnapshot | None: ...

    async def store(
        self, bot_id: int, /, record: TelegramContentSnapshot, ttl: int
    ) -> None: ...

    async def forget(self, bot_id: int, /) -> None: ...


class ITelegramContentCacheOwner(Protocol):
    @property
    def cache(self) -> ITelegramContentCache: ...
