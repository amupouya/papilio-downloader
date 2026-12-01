from typing import Protocol

from anyio.abc import ByteReceiveStream

from src.apps.telegram.appearance.content.domain.dtos.types import ImageFormat
from src.apps.telegram.appearance.content.domain.models.db import (
    TelegramImageModel,
)
from src.apps.telegram.appearance.content.domain.models.images import (
    TelegramImageReference,
)


class ITelegramImageRecords(Protocol):
    async def create(self, data: TelegramImageModel) -> TelegramImageModel: ...

    async def find(
        self, bot_id: int, file_id: int
    ) -> TelegramImageModel | None: ...

    async def owned_ids(self, bot_id: int, file_ids: set[int]) -> set[int]: ...


class ITelegramImages(Protocol):
    async def add(
        self, bot_id: int, file_id: int
    ) -> TelegramImageReference: ...

    async def require(self, bot_id: int, file_id: int) -> None: ...

    async def check_paths(self, bot_id: int, paths: list[str]) -> None: ...


class ITelegramImageValidation(Protocol):
    async def __call__(
        self, mime: ImageFormat, source: ByteReceiveStream
    ) -> None: ...
