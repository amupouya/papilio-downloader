from typing import Protocol

from src.apps.telegram.appearance.miniapp.domain.models.db import (
    MiniAppAppearanceModel,
)


class IMiniAppAppearanceCache(Protocol):
    async def find(self, bot_id: int, /) -> MiniAppAppearanceModel | None: ...

    async def store(
        self, bot_id: int, /, record: MiniAppAppearanceModel, ttl: int
    ) -> None: ...

    async def forget(self, bot_id: int, /) -> None: ...


class IMiniAppAppearanceCacheOwner(Protocol):
    @property
    def cache(self) -> IMiniAppAppearanceCache: ...
