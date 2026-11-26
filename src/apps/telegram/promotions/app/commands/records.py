from papilio.tools.checks import Checks
from papilio.utils.dates import utc_now

from src.apps.telegram.bots.app.interfaces.accounts import ITelegramBots
from src.apps.telegram.promotions.app.interfaces.records import (
    IPromotionChannels,
)
from src.apps.telegram.promotions.app.services.records import PromotionRecords
from src.apps.telegram.promotions.domain.dtos.records import (
    PromotionPatch,
    PromotionWrite,
)
from src.apps.telegram.promotions.domain.models.records import (
    TelegramPromotionModel,
)


class TelegramPromotions(Checks[TelegramPromotionModel]):
    def __init__(
        self,
        records: PromotionRecords,
        bots: ITelegramBots,
        channels: IPromotionChannels,
    ) -> None:
        self.records = records
        self.bots = bots
        self.channels = channels

    async def save(
        self, bot_id: int, data: PromotionWrite
    ) -> TelegramPromotionModel:
        """Resolve a public username and verify any active requirement."""
        access = await self.bots.access(bot_id)
        channel = await self.channels.resolve(access, data.username)
        if data.active:
            await self.channels.require_admin(access, channel.chat_id)
        result = await self.records.save(
            TelegramPromotionModel(
                bot_id=bot_id,
                chat_id=channel.chat_id,
                username=channel.username,
                title=channel.title,
                banner_url=str(data.banner_url) if data.banner_url else None,
                active=data.active,
                active_since=utc_now().replace(microsecond=0),
            )
        )
        return result

    async def change(
        self, bot_id: int, id: int, data: PromotionPatch
    ) -> TelegramPromotionModel:
        """Allow disabling without Telegram and verify explicit activation."""
        self._check_not_empty_dict(data.to_row())
        if data.active is True:
            row = await self.records.get(bot_id, id)
            access = await self.bots.access(bot_id)
            await self.channels.require_admin(access, row.chat_id)
        result = await self.records.change(bot_id, id, data)
        return result
