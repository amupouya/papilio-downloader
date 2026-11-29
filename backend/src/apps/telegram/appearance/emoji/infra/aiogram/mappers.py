from aiogram.types import BufferedInputFile, InputSticker, Sticker, StickerSet

from src.apps.telegram.appearance.emoji.domain.dtos.sets import EmojiAsset
from src.apps.telegram.appearance.emoji.domain.results.sets import (
    EmojiMediaFormat,
    EmojiPreview,
    EmojiSet,
    EmojiSetItem,
)


class EmojiAssetMapper:
    @staticmethod
    def format(sticker: Sticker) -> EmojiMediaFormat:
        """Identify the native media format of a Telegram sticker."""
        result: EmojiMediaFormat = "static"
        if sticker.is_video:
            result = "webm"
        elif sticker.is_animated:
            result = "tgs"
        return result

    @staticmethod
    def sticker(asset: EmojiAsset) -> InputSticker:
        """Build the SDK's static sticker payload."""
        return InputSticker(
            sticker=BufferedInputFile(asset.data, filename=asset.filename),
            format="static",
            emoji_list=[asset.fallback],
        )

    @staticmethod
    def preview(
        data: bytes, motion_type: str | None = None
    ) -> EmojiPreview | None:
        """Classify trusted Telegram bytes against the selected media kind.

        Args:
            data: Bounded bytes from Telegram.
            motion_type: The original media type declared by the sticker.
        Returns:
            A scoped preview, or None if the format could not be recognized.
        """
        result = None
        if data.startswith(b"\xff\xd8\xff"):
            result = EmojiPreview(data, "image/jpeg")
        elif data.startswith(b"RIFF") and data[8:12] == b"WEBP":
            result = EmojiPreview(data, "image/webp")
        elif data.startswith(b"\x89PNG\r\n\x1a\n"):
            result = EmojiPreview(data, "image/png")
        elif motion_type == "video/webm" and data.startswith(
            b"\x1a\x45\xdf\xa3"
        ):
            result = EmojiPreview(data, motion_type)
        elif motion_type == "application/x-tgsticker" and data.startswith(
            b"\x1f\x8b"
        ):
            result = EmojiPreview(data, motion_type)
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
                    True,
                    EmojiAssetMapper.format(item),
                )
                for item in source.stickers
            ),
        )
