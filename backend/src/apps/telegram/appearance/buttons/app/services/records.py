from papilio.infra.db.tools.decorators import transactional

from src.apps.telegram.appearance.buttons.app.interfaces.records import (
    ITelegramButtonRecords,
)
from src.apps.telegram.appearance.buttons.domain.dtos.records import (
    TelegramButtonWrite,
)
from src.apps.telegram.appearance.buttons.domain.models.records import (
    TelegramButtonModel,
)
from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramBots,
)

from ..decorators.records import forget
from ..interfaces.cache import ITelegramButtonCache


class TelegramButtons:
    def __init__(
        self,
        records: ITelegramButtonRecords,
        account: ITelegramBots,
        cache: ITelegramButtonCache,
    ) -> None:
        self.records = records
        self.account = account
        self.cache = cache

    @forget.one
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
