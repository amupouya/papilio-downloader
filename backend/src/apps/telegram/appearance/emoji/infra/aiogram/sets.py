from collections.abc import Buffer
from io import BytesIO

from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.exceptions import ClientDecodeError, TelegramAPIError
from aiogram.methods import (
    AddStickerToSet,
    CreateNewStickerSet,
    GetCustomEmojiStickers,
    GetStickerSet,
)
from aiogram.methods.base import TelegramMethod
from aiogram.types import Sticker
from aiohttp import ClientError
from papilio.errors.exceptions import NotFoundException

from src.apps.telegram.appearance.emoji.domain.dtos.sets import (
    EmojiAsset,
    EmojiSetCreate,
)
from src.apps.telegram.appearance.emoji.domain.errors import TelegramEmojiError
from src.apps.telegram.appearance.emoji.domain.results.sets import (
    EmojiPreview,
    EmojiSet,
)
from src.apps.telegram.appearance.emoji.infra.aiogram.mappers import (
    EmojiAssetMapper,
    EmojiSetMapper,
)
from src.apps.telegram.connections.bots.domain.results.accounts import (
    TelegramBotAccess,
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
        self,
        access: TelegramBotAccess,
        name: str,
        item: str,
        *,
        motion: bool = False,
    ) -> EmojiPreview:
        """Resolve a preview through the bot's authorized sticker set.

        Args:
            access: Credential for the selected Telegram bot.
            name: Set short name.
            item: Stable public ID of one sticker in that set.
            motion: Prefer original animated or video content.
        Returns:
            A preview with a verified file signature.
        Raises:
            NotFoundException: The sticker does not belong to this set.
            TelegramEmojiError: The provider did not supply usable bytes.
        """
        bot = self._bot(access)
        pack = await self._request(bot, GetStickerSet(name=name))
        sticker = None
        for candidate in pack.stickers:
            if candidate.file_unique_id == item:
                sticker = candidate
                break
        if sticker is None:
            raise NotFoundException(
                message="Telegram emoji preview is unavailable",
                message_code="telegram_emoji_preview_not_found",
                entity="TelegramEmoji",
                identifier="id",
                identifier_value=item,
            )
        result = await self._preview_sticker(bot, sticker, motion=motion)
        if result is None:
            raise self._provider_error()
        return result

    async def preview_custom(
        self, access: TelegramBotAccess, id: str
    ) -> EmojiPreview:
        """Resolve one custom emoji directly through the selected bot.

        Args:
            access: Credential of the bot selected by the administrator.
            id: Exact configured Telegram custom emoji ID.
        Returns:
            Original motion or a usable static preview.
        Raises:
            NotFoundException: Telegram did not return the requested emoji.
            TelegramEmojiError: The returned emoji has no usable media.
        """
        bot = self._bot(access)
        found = await self._request(
            bot, GetCustomEmojiStickers(custom_emoji_ids=[id])
        )
        sticker = None
        for candidate in found:
            if candidate.custom_emoji_id == id:
                sticker = candidate
                break
        if sticker is None:
            raise NotFoundException(
                message="Telegram custom emoji is unavailable",
                message_code="telegram_emoji_preview_not_found",
                entity="TelegramEmoji",
                identifier="id",
                identifier_value=id,
            )
        result = await self._preview_sticker(bot, sticker, motion=True)
        if result is None:
            raise self._provider_error()
        return result

    async def _preview_sticker(
        self, bot: Bot, sticker: Sticker, *, motion: bool
    ) -> EmojiPreview | None:
        declared = {
            "webm": "video/webm",
            "tgs": "application/x-tgsticker",
        }.get(EmojiAssetMapper.format(sticker))
        result = None
        if (motion and declared is not None) or sticker.thumbnail is None:
            result = await self._download_preview(
                bot, sticker.file_id, declared
            )
        if result is None and sticker.thumbnail is not None:
            result = await self._download_preview(
                bot, sticker.thumbnail.file_id, None
            )
        return result

    async def _download_preview(
        self, bot: Bot, file_id: str, motion_type: str | None
    ) -> EmojiPreview | None:
        result = None
        try:
            with PreviewBuffer() as destination:
                await bot.download(file_id, destination=destination, timeout=8)
                result = EmojiAssetMapper.preview(
                    destination.getvalue(), motion_type
                )
        except (
            TelegramAPIError,
            ClientDecodeError,
            ClientError,
            TimeoutError,
            OSError,
            ValueError,
        ):
            # The caller may still be able to use the thumbnail.
            pass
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


class PreviewBuffer(BytesIO):
    limit = 512 * 1024

    def write(self, data: Buffer, /) -> int:
        """Reject previews larger than the accepted Telegram image size."""
        if self.tell() + memoryview(data).nbytes > self.limit:
            raise ValueError("Telegram emoji preview is too large")
        return super().write(data)
