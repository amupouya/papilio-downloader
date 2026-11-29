from papilio.tools.checks import Checks

from src.apps.telegram.appearance.emoji.app.interfaces.changes import (
    IEmojiChangeRepository,
)
from src.apps.telegram.appearance.emoji.domain.results.changes import (
    EmojiChange,
)


class EmojiChanges(Checks[EmojiChange]):
    entity = "TelegramEmojiChange"

    def __init__(self, records: IEmojiChangeRepository) -> None:
        self.records = records

    async def get(self, bot_id: int, id: int) -> EmojiChange:
        """Read one change in the selected bot's scope.

        Args:
            bot_id: Local bot identity.
            id: Local change identity.
        Returns:
            The current status and set name.
        Raises:
            NotFoundException: The change is absent or belongs to another bot.
        """
        result = await self.records.owned(bot_id, id)
        return self._check_for_existence("id", id, result)
