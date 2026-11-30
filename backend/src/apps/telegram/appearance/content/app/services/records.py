from papilio.infra.db.transaction import active_transaction, transaction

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

from ..interfaces.cache import ITelegramContentCache


class TelegramContent:
    def __init__(
        self,
        records: ITelegramContentRecords,
        bots: ITelegramBots,
        images: ITelegramImages,
        cache: ITelegramContentCache,
    ) -> None:
        self.records = records
        self.bots = bots
        self.images = images
        self.cache = cache

    async def save(
        self, bot_id: int, data: TelegramContentWrite
    ) -> TelegramContentModel:
        """Replace bot content independently of profile and button settings.

        Args:
            data: Validated named texts and HTTPS or bot-owned image paths.
        Returns:
            The committed content record.
        """
        owns_transaction = active_transaction() is None
        async with transaction():
            await self.bots.get(bot_id)
            images = {key: str(url) for key, url in data.images.items()}
            await self.images.check_paths(bot_id, list(images.values()))
            saved = await self.records.save(
                TelegramContentModel(
                    bot_id=bot_id,
                    texts=data.texts,
                    images=images,
                )
            )
        if owns_transaction:
            await self.cache.forget(bot_id)
        return saved
