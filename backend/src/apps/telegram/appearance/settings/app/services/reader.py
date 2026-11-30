from papilio.tools.checks import Checks

from src.apps.telegram.appearance.settings.domain.models.db import (
    TelegramSettingModel,
)

from ..decorators.records import cache
from ..interfaces.cache import ITelegramSettingCache
from ..interfaces.records import ITelegramSettingRecords


class TelegramSettingsReaderService(Checks[TelegramSettingModel]):
    entity = "TelegramSetting"

    def __init__(
        self, records: ITelegramSettingRecords, cache: ITelegramSettingCache
    ) -> None:
        self.records = records
        self.cache = cache

    @cache.by_bot
    async def find_current(self, bot_id: int) -> TelegramSettingModel | None:
        """Read the configured profile or None if the bot has no override."""
        record = await self.records.find_current(bot_id)
        return record

    async def current(self, bot_id: int) -> TelegramSettingModel:
        """Require the selected bot's saved profile settings."""
        record = await self.find_current(bot_id)
        return self._check_for_existence("bot_id", bot_id, record)
