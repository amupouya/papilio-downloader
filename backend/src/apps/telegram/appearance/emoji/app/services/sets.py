from src.apps.telegram.appearance.emoji.app.interfaces.sets import (
    ITelegramEmojiGateway,
)
from src.apps.telegram.appearance.emoji.domain.results.sets import (
    EmojiPreview,
    EmojiSet,
)
from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramBots,
)


class TelegramEmoji:
    def __init__(
        self, bots: ITelegramBots, gateway: ITelegramEmojiGateway
    ) -> None:
        self.bots = bots
        self.gateway = gateway

    async def get_set(self, bot_id: int, name: str) -> EmojiSet:
        """Read the actual items and fallbacks in a Telegram sticker set."""
        access = await self.bots.access(bot_id)
        result = await self.gateway.get_set(access, name)
        return result

    async def preview(
        self, bot_id: int, name: str, item: str, *, motion: bool = False
    ) -> EmojiPreview:
        """Fetch a preview of a named member of this bot's selected set.

        Args:
            bot_id: Registered local bot identity.
            name: Telegram sticker set name.
            item: Public unique ID of one set member.
            motion: Prefer original animation, with a thumbnail fallback.
        Returns:
            Bytes and media type for the selected sticker.
        """
        access = await self.bots.access(bot_id)
        result = await self.gateway.preview(access, name, item, motion=motion)
        return result

    async def preview_custom(self, bot_id: int, id: str) -> EmojiPreview:
        """Load the preview for an already selected Telegram custom emoji.

        Args:
            bot_id: Local bot identity.
            id: Telegram custom emoji identity, preserved as decimal text.
        Returns:
            The original preview when available, or its thumbnail.
        """
        access = await self.bots.access(bot_id)
        result = await self.gateway.preview_custom(access, id)
        return result
