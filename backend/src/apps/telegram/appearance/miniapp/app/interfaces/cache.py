from typing import Protocol

from ...domain.models.records import MiniAppAppearanceModel


class IMiniAppAppearanceCache(Protocol):
    async def find(self, bot_id: int) -> MiniAppAppearanceModel | None: ...

    async def store(
        self, record: MiniAppAppearanceModel, ttl: int
    ) -> None: ...

    async def forget(self, bot_id: int) -> None: ...
