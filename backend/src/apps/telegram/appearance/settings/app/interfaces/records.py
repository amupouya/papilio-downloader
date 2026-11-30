from typing import Protocol

from src.apps.telegram.appearance.settings.domain.dtos.records import (
    TelegramSettingWrite,
)
from src.apps.telegram.appearance.settings.domain.models.records import (
    TelegramSettingModel,
)


class ITelegramSettingsReaderService(Protocol):
    async def find_current(
        self, bot_id: int
    ) -> TelegramSettingModel | None: ...

    async def current(self, bot_id: int) -> TelegramSettingModel: ...


class ITelegramSettings(Protocol):
    async def save(
        self, bot_id: int, data: TelegramSettingWrite
    ) -> TelegramSettingModel: ...


class ITelegramSettingRecords(Protocol):
    async def find_current(
        self, bot_id: int
    ) -> TelegramSettingModel | None: ...

    async def save(
        self, record: TelegramSettingModel
    ) -> TelegramSettingModel: ...
