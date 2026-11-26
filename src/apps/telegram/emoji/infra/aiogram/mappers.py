from aiogram.types import BufferedInputFile, InputSticker, StickerSet

from src.apps.telegram.emoji.domain.dtos.sets import EmojiAsset
from src.apps.telegram.emoji.domain.results.sets import (
    EmojiPreview,
    EmojiSet,
    EmojiSetItem,
)


class EmojiAssetMapper:
    @staticmethod
    def sticker(asset: EmojiAsset) -> InputSticker:
        """Build the SDK's static sticker payload."""
        return InputSticker(
            sticker=BufferedInputFile(asset.data, filename=asset.filename),
            format="static",
            emoji_list=[asset.fallback],
        )

    @staticmethod
    def preview(data: bytes) -> EmojiPreview | None:
        """Identify the format of Telegram's returned thumbnail."""
        result = None
        if data.startswith(b"\xff\xd8\xff"):
            result = EmojiPreview(data, "image/jpeg")
        elif data.startswith(b"RIFF") and data[8:12] == b"WEBP":
            result = EmojiPreview(data, "image/webp")
        elif data.startswith(b"\x89PNG\r\n\x1a\n"):
            result = EmojiPreview(data, "image/png")
        return result


class EmojiSetMapper:
    @staticmethod
    def result(source: StickerSet) -> EmojiSet:
        """Project safe selectable entries from the Telegram catalogue."""
        return EmojiSet(
            name=source.name,
            title=source.title,
            kind=source.sticker_type,
            items=tuple(
                EmojiSetItem(
                    item.file_unique_id,
                    item.emoji,
                    item.custom_emoji_id,
                    item.thumbnail is not None,
                )
                for item in source.stickers
            ),
        )
