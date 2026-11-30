from papilio.tools.checks import Checks

from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramBots,
)

from ...domain.defaults import effective_content
from ...domain.dtos.snapshots import TelegramContentSnapshot
from ..decorators.records import cache
from ..interfaces.cache import ITelegramContentCache
from ..interfaces.records import ITelegramContentRecords


class TelegramContentReaderService(Checks[TelegramContentSnapshot]):
    entity = "TelegramContent"

    def __init__(
        self,
        records: ITelegramContentRecords,
        cache: ITelegramContentCache,
        bots: ITelegramBots,
    ) -> None:
        self.records = records
        self.cache = cache
        self.bots = bots

    @cache.by_bot
    async def find_current(
        self, bot_id: int
    ) -> TelegramContentSnapshot | None:
        """Read seeded defaults overlaid with the selected bot's edits."""
        record = await self.records.find_current(bot_id)
        defaults = await self.records.find_defaults()
        result = None
        if defaults is not None or record is not None:
            result = effective_content(defaults, record)
        return result

    async def current(self, bot_id: int) -> TelegramContentSnapshot:
        await self.bots.get(bot_id)
        record = await self.find_current(bot_id)
        return self._check_for_existence("bot_id", bot_id, record)
