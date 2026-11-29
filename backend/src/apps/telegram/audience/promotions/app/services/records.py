from collections.abc import Sequence

from papilio.infra.db.tools.decorators import transactional
from papilio.schemas.results import PagedType
from papilio.tools.checks import Checks

from src.apps.telegram.audience.promotions.app.interfaces.records import (
    IPromotionRecords,
)
from src.apps.telegram.audience.promotions.domain.dtos.records import (
    PromotionPage,
    PromotionPatch,
)
from src.apps.telegram.audience.promotions.domain.models.records import (
    TelegramPromotionModel,
)


class PromotionRecords(Checks[TelegramPromotionModel]):
    entity = "telegram_promotion"

    def __init__(self, records: IPromotionRecords) -> None:
        self.records = records

    async def list(
        self, bot_id: int, query: PromotionPage
    ) -> PagedType[TelegramPromotionModel]:
        """Read a bounded page of this bot's promotions."""
        result = await self.records.page(
            bot_id,
            limit=query.per_page,
            offset=(query.page - 1) * query.per_page,
        )
        return result

    async def get(self, bot_id: int, id: int) -> TelegramPromotionModel:
        """Require an existing promotion under its owning bot."""
        row = await self.records.owned(bot_id, id)
        return self._check_for_existence("id", id, row)

    async def active(self, bot_id: int) -> Sequence[TelegramPromotionModel]:
        """Read only the promotions currently required for download."""
        result = await self.records.active(bot_id)
        return result

    async def find_channel(
        self, bot_id: int, chat_id: int
    ) -> TelegramPromotionModel | None:
        """Find a tracked Telegram channel, including inactive promotions."""
        result = await self.records.find_channel(bot_id, chat_id)
        return result

    @transactional
    async def save(
        self, row: TelegramPromotionModel, *, data: PromotionPatch
    ) -> TelegramPromotionModel:
        """Save the verified channel and its configured appearance."""
        result = await self.records.save(row, data=data)
        return result

    @transactional
    async def change(
        self, bot_id: int, id: int, data: PromotionPatch
    ) -> TelegramPromotionModel:
        """Change only provided settings under the owning bot."""
        row = await self.records.change(bot_id, id, data)
        return self._check_for_existence("id", id, row)
