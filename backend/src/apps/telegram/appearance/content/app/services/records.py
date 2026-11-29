from papilio.infra.db.tools.decorators import transactional
from papilio.tools.checks import Checks

from src.apps.telegram.appearance.content.app.interfaces.images import (
    ITelegramImages,
)
from src.apps.telegram.appearance.content.app.interfaces.records import (
    ITelegramContentRecords,
)
from src.apps.telegram.appearance.content.domain.dtos.records import (
    TelegramContentWrite,
)
from src.apps.telegram.appearance.content.domain.models.records import (
    TelegramContentModel,
)
from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramBots,
)


class TelegramContent(Checks[TelegramContentModel]):
    entity = "TelegramContent"

    def __init__(
        self,
        records: ITelegramContentRecords,
        bots: ITelegramBots,
        images: ITelegramImages,
    ) -> None:
        self.records = records
        self.bots = bots
        self.images = images

    async def find_current(self, bot_id: int) -> TelegramContentModel | None:
        """Read optional design settings for the selected bot.

        Args:
            bot_id: Registered bot's local identity.
        Returns:
            Saved record, or None if the bot uses defaults.
        """
        result = await self.records.find_current(bot_id)
        return result

    async def current(self, bot_id: int) -> TelegramContentModel:
        """Require the saved bot message content.

        Returns:
            The named texts and image references.
        Raises:
            NotFoundException: No content has been saved.
        """
        record = await self.find_current(bot_id)
        return self._check_for_existence("bot_id", bot_id, record)

    @transactional
    async def save(
        self, bot_id: int, data: TelegramContentWrite
    ) -> TelegramContentModel:
        """Replace bot content independently of profile and button settings.

        Args:
            data: Validated named texts and HTTPS or bot-owned image paths.
        Returns:
            The committed content record.
        """
        await self.bots.get(bot_id)
        images = {key: str(url) for key, url in data.images.items()}
        await self.images.check_paths(bot_id, list(images.values()))
        record = TelegramContentModel(
            bot_id=bot_id,
            texts=data.texts,
            images=images,
        )
        saved = await self.records.save(record)
        return saved
