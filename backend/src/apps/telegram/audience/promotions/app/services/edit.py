from papilio.tools.checks import Checks
from papilio.utils.dates import utc_now
from pydantic_core import MISSING

from src.apps.telegram.appearance.content.app.interfaces.images import (
    ITelegramImages,
)
from src.apps.telegram.audience.promotions.app.interfaces.records import (
    IPromotionChannels,
)
from src.apps.telegram.audience.promotions.app.services.records import (
    PromotionRecords,
)
from src.apps.telegram.audience.promotions.domain.dtos.records import (
    PromotionPatch,
    PromotionWrite,
)
from src.apps.telegram.audience.promotions.domain.models.records import (
    TelegramPromotionModel,
)
from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramBots,
)


class TelegramPromotions(Checks[TelegramPromotionModel]):
    def __init__(
        self,
        records: PromotionRecords,
        bots: ITelegramBots,
        channels: IPromotionChannels,
        images: ITelegramImages,
    ) -> None:
        self.records = records
        self.bots = bots
        self.channels = channels
        self.images = images

    async def save(
        self, bot_id: int, data: PromotionWrite
    ) -> TelegramPromotionModel:
        """Resolve a public username and preserve omitted settings."""
        banner = None
        if data.banner_url is not MISSING and data.banner_url is not None:
            banner = str(data.banner_url)
            await self.images.check_paths(bot_id, [banner])
        access = await self.bots.access(bot_id)
        channel = await self.channels.resolve(access, data.username)
        if data.active is True or (
            data.active is MISSING
            and await self.records.find_channel(bot_id, channel.chat_id)
            is None
        ):
            await self.channels.require_admin(access, channel.chat_id)
        result = await self.records.save(
            TelegramPromotionModel(
                bot_id=bot_id,
                chat_id=channel.chat_id,
                username=channel.username,
                title=channel.title,
                banner_url=banner,
                active=data.active is not False,
                active_since=utc_now().replace(microsecond=0),
            ),
            data=data,
        )
        return result

    async def change(
        self, bot_id: int, id: int, data: PromotionPatch
    ) -> TelegramPromotionModel:
        """Allow disabling without Telegram and verify explicit activation."""
        self._check_not_empty_dict(data.to_row())
        if data.banner_url is not MISSING and data.banner_url is not None:
            await self.images.check_paths(bot_id, [str(data.banner_url)])
        if data.active is True:
            row = await self.records.get(bot_id, id)
            access = await self.bots.access(bot_id)
            await self.channels.require_admin(access, row.chat_id)
        result = await self.records.change(bot_id, id, data)
        return result
