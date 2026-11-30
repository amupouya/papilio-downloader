from papilio.infra.db.transaction import active_transaction
from papilio.tools.checks import Checks

from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramBots,
)

from ...domain.dtos.snapshots import TelegramContentSnapshot
from ..interfaces.cache import ITelegramContentCache
from ..interfaces.records import ITelegramContentRecords


class TelegramContentQuery(Checks[TelegramContentSnapshot]):
    entity = "TelegramContent"
    ttl = 60

    def __init__(
        self,
        records: ITelegramContentRecords,
        cache: ITelegramContentCache,
        bots: ITelegramBots,
    ) -> None:
        self.records = records
        self.cache = cache
        self.bots = bots

    async def find_current(
        self, bot_id: int
    ) -> TelegramContentSnapshot | None:
        """Read effective copy and skip caching uncommitted data."""
        use_cache = active_transaction() is None
        result = await self.cache.find(bot_id) if use_cache else None
        if result is None:
            record = await self.records.find_current(bot_id)
            texts = record.texts if record else {}
            preset = None
            if "welcome" not in texts and "welcome_markdown" not in texts:
                preset = await self.records.find_welcome()
            if preset is not None or record is not None:
                result = TelegramContentSnapshot(
                    texts={**(preset or {}), **texts},
                    images=record.images if record else {},
                )
                if use_cache and (
                    preset is not None
                    or "welcome" in texts
                    or "welcome_markdown" in texts
                ):
                    await self.cache.store(bot_id, result, self.ttl)
        return result

    async def current(self, bot_id: int) -> TelegramContentSnapshot:
        await self.bots.get(bot_id)
        record = await self.find_current(bot_id)
        return self._check_for_existence("bot_id", bot_id, record)
