from papilio.infra.db.tools.decorators import transactional
from papilio.tools.checks import Checks

from src.apps.telegram.appearance.buttons.app.interfaces.records import (
    ITelegramButtonRecords,
)
from src.apps.telegram.appearance.buttons.domain.dtos.records import (
    TelegramButtonWrite,
)
from src.apps.telegram.appearance.buttons.domain.models.records import (
    TelegramButtonModel,
)
from src.apps.telegram.appearance.buttons.domain.results.appearance import (
    TelegramButtonAppearance,
)
from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramBots,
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
    async def appearances(
        self, bot_id: int
    ) -> dict[str, TelegramButtonAppearance]:
        """Read all saved runtime appearances for the selected bot.

        Args:
            bot_id: Registered bot's local identity.
        Returns:
            Effective appearances indexed by stable button key.
        """
        records = await self.records.list(bot_id)
        result = {}
        if records:
            bot = await self.account.get(bot_id)
            result = {
                record.key: TelegramButtonAppearance.for_account(
                    record, premium=bot.owner_premium, connected=bot.connected
                )
                for record in records
            }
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
        bot = await self.account.get(bot_id)
        return TelegramButtonAppearance.for_account(
            record, premium=bot.owner_premium, connected=bot.connected
        )

    @transactional
    async def find_appearance(
        self, bot_id: int, key: str
    ) -> TelegramButtonAppearance | None:
        """Read the effective preference for one optional bot button.

        Args:
            bot_id: Registered bot's local identity.
            key: Stable button key.
        Returns:
            Effective appearance, or None when the bot uses defaults.
        """
        record = await self.records.find(bot_id, key)
        result = None
        if record is not None:
            bot = await self.account.get(bot_id)
            result = TelegramButtonAppearance.for_account(
                record, premium=bot.owner_premium, connected=bot.connected
            )
        return result
