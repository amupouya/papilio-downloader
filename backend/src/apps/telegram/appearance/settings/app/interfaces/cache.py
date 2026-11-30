from typing import Protocol

from src.apps.telegram.appearance.settings.domain.models.db import (
    TelegramSettingModel,
)


class ITelegramSettingCache(Protocol):
    async def find(self, bot_id: int, /) -> TelegramSettingModel | None: ...

    async def store(
        self, bot_id: int, /, record: TelegramSettingModel, ttl: int
    ) -> None: ...

    async def forget(self, bot_id: int, /) -> None: ...


class ITelegramSettingCacheOwner(Protocol):
    @property
    def cache(self) -> ITelegramSettingCache: ...
