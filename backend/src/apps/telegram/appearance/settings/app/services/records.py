from papilio.infra.db.tools.decorators import transactional

from src.apps.telegram.appearance.settings.app.interfaces.records import (
    ITelegramSettingRecords,
)
from src.apps.telegram.appearance.settings.domain.dtos.records import (
    TelegramSettingWrite,
)
from src.apps.telegram.appearance.settings.domain.models.records import (
    TelegramSettingModel,
)
from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramBots,
)

from ..decorators.records import forget
from ..interfaces.cache import ITelegramSettingCache


class TelegramSettings:
    def __init__(
        self,
        records: ITelegramSettingRecords,
        bots: ITelegramBots,
        cache: ITelegramSettingCache,
    ) -> None:
        self.records = records
        self.bots = bots
        self.cache = cache

    @forget.one
    @transactional
    async def save(
        self, bot_id: int, data: TelegramSettingWrite
    ) -> TelegramSettingModel:
        """Replace the profile in a single transaction.

        Args:
            data: Validated profile and Mini App address.
        Returns:
            Saved settings with stable identity and creation timestamp.
        """
        await self.bots.get(bot_id)
        record = TelegramSettingModel(
            bot_id=bot_id,
            name=data.name,
            description=data.description,
            mini_app_url=str(data.mini_app_url) if data.mini_app_url else None,
            delete_after_save=data.delete_after_save,
            ph_delete_after_seconds=data.ph_delete_after_seconds,
        )
        saved = await self.records.save(record)
        return saved
