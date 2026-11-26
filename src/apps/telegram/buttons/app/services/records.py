from papilio.infra.db.tools.decorators import transactional
from papilio.tools.checks import Checks

from src.apps.telegram.bots.app.interfaces.accounts import ITelegramBots
from src.apps.telegram.buttons.app.interfaces.records import (
    ITelegramButtonRecords,
)
from src.apps.telegram.buttons.domain.dtos.records import TelegramButtonWrite
from src.apps.telegram.buttons.domain.models.records import TelegramButtonModel
from src.apps.telegram.buttons.domain.results.appearance import (
    TelegramButtonAppearance,
)


class TelegramButtons(Checks[TelegramButtonModel]):
    entity = "TelegramButton"

    def __init__(
        self, records: ITelegramButtonRecords, account: ITelegramBots
    ) -> None:
        self.records = records
        self.account = account

    @transactional
    async def current(self, bot_id: int, key: str) -> TelegramButtonModel:
        """Require the saved style for the active bot's named button.

        Args:
            key: Stable button key.
        Returns:
            Its saved preferences.
        Raises:
            NotFoundException: The bot has no setting for this key.
        """
        record = await self.records.find(bot_id, key)
        return self._check_for_existence("key", key, record)

    @transactional
    async def save(
        self, bot_id: int, key: str, data: TelegramButtonWrite
    ) -> TelegramButtonModel:
        """Save the chosen style and icons for the selected bot.

        Args:
            key: Stable button key.
            data: Color, normal emoji and optional custom emoji ID.
        Returns:
            The saved preference with its bot identity.
        """
        await self.account.get(bot_id)
        record = TelegramButtonModel(
            bot_id=bot_id,
            key=key,
            style=data.style,
            emoji=data.emoji,
            custom_emoji_id=data.custom_emoji_id,
        )
        saved = await self.records.save(record)
        return saved

    @transactional
    async def find_appearance(
        self, bot_id: int, key: str
    ) -> TelegramButtonAppearance | None:
        """Read an optional effective appearance for the selected bot.

        Args:
            bot_id: Registered bot's local identity.
            key: Stable button key.
        Returns:
            Effective appearance or None when no preference was saved.
        """
        record = await self.records.find(bot_id, key)
        if record is None:
            return None
        result = await self._appearance(record)
        return result

    async def appearance(
        self, bot_id: int, key: str
    ) -> TelegramButtonAppearance:
        """Resolve the appearance for the current, observed account.

        Args:
            key: Stable button key.
        Returns:
            The color and usable icon. Unknown Premium uses the plain emoji.
        """
        record = await self.current(bot_id, key)
        result = await self._appearance(record)
        return result

    async def _appearance(
        self, record: TelegramButtonModel
    ) -> TelegramButtonAppearance:
        bot = await self.account.get(record.bot_id)
        premium = bot.owner_premium if bot.connected is True else None
        return TelegramButtonAppearance.for_account(record, premium)
