from src.apps.telegram.bots.app.interfaces.accounts import ITelegramBots
from src.apps.telegram.emoji.app.interfaces.sets import ITelegramEmojiGateway
from src.apps.telegram.emoji.domain.results.sets import EmojiPreview, EmojiSet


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

    async def preview(self, bot_id: int, name: str, item: str) -> EmojiPreview:
        """Fetch the thumbnail of a named member of the selected set."""
        access = await self.bots.access(bot_id)
        result = await self.gateway.preview(access, name, item)
        return result
