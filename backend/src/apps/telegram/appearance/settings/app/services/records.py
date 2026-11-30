from papilio.infra.db.tools.decorators import transactional
from papilio.tools.checks import Checks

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


class TelegramSettings(Checks[TelegramSettingModel]):
    entity = "TelegramSetting"

    def __init__(
        self, records: ITelegramSettingRecords, bots: ITelegramBots
    ) -> None:
        self.records = records
        self.bots = bots

    async def find_current(self, bot_id: int) -> TelegramSettingModel | None:
        """Read optional design settings for the selected bot.

        Args:
            bot_id: Registered bot's local identity.
        Returns:
            Saved record, or None if the bot uses defaults.
        """
        result = await self.records.find_current(bot_id)
        return result

    async def current(self, bot_id: int) -> TelegramSettingModel:
        """Require the saved Telegram appearance.

        Returns:
            The selected bot's display name, description and Mini App URL.
        Raises:
            NotFoundException: The appearance has never been saved.
        """
        record = await self.find_current(bot_id)
        return self._check_for_existence("bot_id", bot_id, record)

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
