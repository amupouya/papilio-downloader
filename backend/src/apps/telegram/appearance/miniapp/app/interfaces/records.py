from typing import Protocol

from ...domain.dtos.records import MiniAppAppearanceWrite
from ...domain.models.records import MiniAppAppearanceModel


class IMiniAppAppearanceRecords(Protocol):
    async def get_by_id(self, id: int) -> MiniAppAppearanceModel | None: ...

    async def save(
        self, record: MiniAppAppearanceModel
    ) -> MiniAppAppearanceModel: ...


class IMiniAppAppearanceReaderService(Protocol):
    async def get(self, bot_id: int) -> MiniAppAppearanceModel: ...


class IMiniAppAppearanceService(Protocol):
    async def save(
        self, bot_id: int, data: MiniAppAppearanceWrite
    ) -> MiniAppAppearanceModel: ...
