from papilio.infra.db.tools.conflicts import handle_conflicts
from papilio.infra.db.tools.decorators import transactional
from papilio_tasks.apps.outbox import OutboxWriter
from papilio_tasks.apps.outbox import decorators as outbox

from src.apps.telegram.appearance.emoji.app.interfaces.changes import (
    IEmojiChangeRepository,
)
from src.apps.telegram.appearance.emoji.app.validators.sets import SetValidator
from src.apps.telegram.appearance.emoji.domain.dtos.sets import (
    EmojiAsset,
    EmojiSetCreate,
)
from src.apps.telegram.appearance.emoji.domain.enums.sticker import StickerType
from src.apps.telegram.appearance.emoji.domain.models.db import (
    TelegramEmojiChangeModel,
)
from src.apps.telegram.appearance.emoji.domain.models.events import (
    EmojiChangeRequested,
)
from src.apps.telegram.appearance.emoji.infra.broker.publishers import (
    emoji_change_requested,
)
from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramBots,
)
from src.shared.messenger.changes import TelegramChangeStatus


class EmojiChangeService:
    def __init__(
        self,
        bots: ITelegramBots,
        records: IEmojiChangeRepository,
        outbox: OutboxWriter,
    ) -> None:
        self.bots = bots
        self.records = records
        self.outbox = outbox

    async def create(
        self, bot_id: int, data: EmojiSetCreate
    ) -> TelegramEmojiChangeModel:
        """Accept creation of a new set.

        Args:
            bot_id: Local bot that manages the set.
            data: The set metadata and first static image.
        Returns:
            The queued change.
        """
        result = await self._submit(
            bot_id, data.name, data.asset, title=data.title, kind=data.kind
        )
        return result

    async def add(
        self, bot_id: int, name: str, asset: EmojiAsset
    ) -> TelegramEmojiChangeModel:
        """Accept addition to one set.

        Args:
            bot_id: Local bot that manages the set.
            name: Telegram set name.
            asset: Bounded static image and fallback.
        Returns:
            The queued change.
        """
        result = await self._submit(bot_id, name, asset, title=None, kind=None)
        return result

    @staticmethod
    def _event(record: TelegramEmojiChangeModel) -> EmojiChangeRequested:
        return EmojiChangeRequested.model_construct(id=record.id)

    @transactional
    @handle_conflicts(
        entity="TelegramEmojiChange",
        message="An emoji set change is already pending",
        message_code="telegram_emoji_change_pending",
    )
    @outbox.publish(
        emoji_change_requested,
        select=_event,
    )
    async def _submit(
        self,
        bot_id: int,
        name: str,
        asset: EmojiAsset,
        *,
        title: str | None,
        kind: StickerType | None,
    ) -> TelegramEmojiChangeModel:
        bot = await self.bots.get(bot_id)
        SetValidator.require_owner(bot.owner_telegram_id)
        result = await self.records.create(
            TelegramEmojiChangeModel.model_construct(
                bot_id=bot_id,
                name=name,
                status=TelegramChangeStatus.QUEUED,
                title=title,
                kind=kind,
                image=asset.data,
                filename=asset.filename,
                fallback=asset.fallback,
            )
        )
        return result
