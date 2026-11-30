from papilio.infra.db.tools.decorators import transactional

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

from ...domain.defaults import effective_content
from ...domain.dtos.snapshots import TelegramContentSnapshot
from ..decorators.records import forget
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

    @forget.one
    @transactional
    async def save(
        self, bot_id: int, data: TelegramContentWrite
    ) -> TelegramContentSnapshot:
        """Replace bot content independently of profile and button settings.

        Args:
            data: Validated named texts and HTTPS or bot-owned image paths.
        Returns:
            The effective content including inherited defaults.
        """
        await self.bots.get(bot_id)
        images = {key: str(url) for key, url in data.images.items()}
        await self.images.check_paths(bot_id, list(images.values()))
        defaults = await self.records.find_defaults()
        inherited = defaults.texts if defaults is not None else {}
        saved = await self.records.save(
            TelegramContentModel(
                bot_id=bot_id,
                texts={
                    key: value
                    for key, value in data.texts.items()
                    if inherited.get(key) != value
                },
                images=images,
            )
        )
        return effective_content(defaults, saved)
