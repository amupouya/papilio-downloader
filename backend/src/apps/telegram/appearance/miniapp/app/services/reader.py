from src.apps.telegram.appearance.miniapp.domain.models.db import (
    MiniAppAppearanceModel,
)

from ...domain.enums.templates import MiniAppTemplate
from ..decorators.cache import cache
from ..interfaces.appearance import IMiniAppAppearanceRecords
from ..interfaces.cache import IMiniAppAppearanceCache


class MiniAppAppearanceReaderService:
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
        record = await self.find_current(bot_id)
        return record or MiniAppAppearanceModel(
            id=bot_id, template=MiniAppTemplate.FOCUS
        )

    @cache.by_bot
    async def find_current(self, bot_id: int) -> MiniAppAppearanceModel | None:
        """Read the saved bot-specific branding, without fabricating a row."""
        record = await self.records.get_by_id(bot_id)
        return record
