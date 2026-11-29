from papilio.infra.db.transaction import active_transaction

from ...domain.enums.templates import MiniAppTemplate
from ...domain.models.records import MiniAppAppearanceModel
from ..interfaces.cache import IMiniAppAppearanceCache
from ..interfaces.records import IMiniAppAppearanceRecords


class MiniAppAppearanceQuery:
    ttl = 60

    def __init__(
        self,
        records: IMiniAppAppearanceRecords,
        cache: IMiniAppAppearanceCache,
    ) -> None:
        self.records = records
        self.cache = cache

    async def get(self, bot_id: int) -> MiniAppAppearanceModel:
        """Read a bot's appearance with a read-through cache.

        Args:
            bot_id: Local ID of an authorized bot.

        Returns:
            The saved appearance, or the default layout before the first save.
        """
        use_cache = active_transaction() is None
        record = await self.cache.find(bot_id) if use_cache else None
        if record is None:
            record = await self.records.get_by_id(bot_id)
            if record is not None and use_cache:
                await self.cache.store(record, self.ttl)
        return record or MiniAppAppearanceModel(
            id=bot_id, template=MiniAppTemplate.FOCUS
        )
