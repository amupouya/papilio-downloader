from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.exceptions import ClientDecodeError, TelegramAPIError
from aiogram.methods import AddStickerToSet, CreateNewStickerSet, GetStickerSet
from aiogram.methods.base import TelegramMethod
from aiohttp import ClientError
from papilio.errors.exceptions import NotFoundException

from src.apps.telegram.bots.domain.results.accounts import TelegramBotAccess
from src.apps.telegram.emoji.domain.dtos.sets import EmojiAsset, EmojiSetCreate
from src.apps.telegram.emoji.domain.errors import TelegramEmojiError
from src.apps.telegram.emoji.domain.results.sets import EmojiPreview, EmojiSet
from src.apps.telegram.emoji.infra.aiogram.mappers import (
    EmojiAssetMapper,
    EmojiSetMapper,
)
from src.shared.messenger.changes import TelegramChangeStatus
from src.shared.messenger.mutations import TelegramMutation


class TelegramEmojiGateway:
    def __init__(self, session: BaseSession) -> None:
        self.session = session

    async def get_set(self, access: TelegramBotAccess, name: str) -> EmojiSet:
        """Read a native set by short name and map selectable metadata."""
        result = await self._request(
            self._bot(access), GetStickerSet(name=name)
        )
        return EmojiSetMapper.result(result)

    async def preview(
        self, access: TelegramBotAccess, name: str, item: str
    ) -> EmojiPreview:
        """Download a set member's thumbnail through the shared SDK session."""
        bot = self._bot(access)
        pack = await self._request(bot, GetStickerSet(name=name))
        thumbnail = next(
            (
                sticker.thumbnail
                for sticker in pack.stickers
                if sticker.file_unique_id == item
            ),
            None,
        )
        if thumbnail is None:
            raise NotFoundException(
                message="Telegram emoji preview is unavailable",
                message_code="telegram_emoji_preview_not_found",
                entity="TelegramEmoji",
                identifier="id",
                identifier_value=item,
            )
        try:
            stream = await bot.download(thumbnail)
        except (
            TelegramAPIError,
            ClientDecodeError,
            ClientError,
            TimeoutError,
        ):
            raise self._provider_error() from None
        data = stream.read() if stream is not None else b""
        result = EmojiAssetMapper.preview(data)
        if result is None:
            raise self._provider_error()
        return result

    async def create_set(
        self, access: TelegramBotAccess, data: EmojiSetCreate, owner_id: int
    ) -> TelegramChangeStatus:
        """Send a native createNewStickerSet mutation for one static asset."""
        result = await TelegramMutation.apply(
            self._bot(access),
            CreateNewStickerSet(
                user_id=owner_id,
                name=data.name,
                title=data.title,
                stickers=[EmojiAssetMapper.sticker(data.asset)],
                sticker_type=data.kind.value,
            ),
        )
        return result

    async def add(
        self,
        access: TelegramBotAccess,
        name: str,
        asset: EmojiAsset,
        owner_id: int,
    ) -> TelegramChangeStatus:
        """Add an uploaded static sticker to the selected native set."""
        result = await TelegramMutation.apply(
            self._bot(access),
            AddStickerToSet(
                user_id=owner_id,
                name=name,
                sticker=EmojiAssetMapper.sticker(asset),
            ),
        )
        return result

    def _bot(self, access: TelegramBotAccess) -> Bot:
        return Bot(access.token.get_secret_value(), session=self.session)

    @staticmethod
    def _provider_error() -> TelegramEmojiError:
        return TelegramEmojiError(
            message="Telegram emoji operation could not be confirmed",
            message_code="telegram_emoji_unconfirmed",
            status_code=502,
        )

    async def _request[T](self, bot: Bot, method: TelegramMethod[T]) -> T:
        try:
            result = await bot(method)
        except (TelegramAPIError, ClientDecodeError):
            raise self._provider_error() from None
        return result
