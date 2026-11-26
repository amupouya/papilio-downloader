from aiogram.types import StickerSet

from src.apps.telegram.emoji.domain.results.sets import EmojiSet, EmojiSetItem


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
