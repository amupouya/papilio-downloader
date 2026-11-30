from papilio.tools.checks import Checks

from src.apps.telegram.appearance.buttons.app.helper.appearance import (
    ButtonPresentation,
)
from src.apps.telegram.appearance.buttons.domain.models.appearance import (
    TelegramButtonAppearance,
)
from src.apps.telegram.appearance.buttons.domain.models.db import (
    TelegramButtonModel,
)
from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramBots,
)

from ...domain.dtos.snapshots import TelegramButtonSettings
from ..decorators.records import cache
from ..interfaces.cache import ITelegramButtonCache
from ..interfaces.records import ITelegramButtonRecords


class TelegramButtonReaderService(Checks[TelegramButtonModel]):
    entity = "TelegramButton"

    def __init__(
        self,
        records: ITelegramButtonRecords,
        cache: ITelegramButtonCache,
        account: ITelegramBots,
    ) -> None:
        self.records = records
        self.cache = cache
        self.account = account

    @cache.by_bot
    async def by_bot(self, bot_id: int) -> TelegramButtonSettings:
        """Read the bot's complete set of saved button overrides."""
        records = await self.records.list(bot_id)
        return TelegramButtonSettings(items=list(records))

    async def current(self, bot_id: int, key: str) -> TelegramButtonModel:
        """Require the saved setting for the bot's named button."""
        record = await self.records.find(bot_id, key)
        return self._check_for_existence("key", key, record)

    async def appearances(
        self, bot_id: int
    ) -> dict[str, TelegramButtonAppearance]:
        """Resolve all preferences against the bot's current capabilities."""
        records = await self.by_bot(bot_id)
        result = {}
        if records.items:
            bot = await self.account.get(bot_id)
            result = {
                record.key: ButtonPresentation.for_account(
                    record, premium=bot.owner_premium, connected=bot.connected
                )
                for record in records.items
            }
        return result

    async def appearance(
        self, bot_id: int, key: str
    ) -> TelegramButtonAppearance:
        """Require and resolve one saved button."""
        record = await self.current(bot_id, key)
        bot = await self.account.get(bot_id)
        return ButtonPresentation.for_account(
            record, premium=bot.owner_premium, connected=bot.connected
        )

    async def find_appearance(
        self, bot_id: int, key: str
    ) -> TelegramButtonAppearance | None:
        """Resolve one saved button or return None for an unset override."""
        record = await self.records.find(bot_id, key)
        result = None
        if record is not None:
            bot = await self.account.get(bot_id)
            result = ButtonPresentation.for_account(
                record, premium=bot.owner_premium, connected=bot.connected
            )
        return result
