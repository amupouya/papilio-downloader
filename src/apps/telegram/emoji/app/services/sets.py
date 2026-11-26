from src.apps.telegram.bots.app.interfaces.accounts import ITelegramBots
from src.apps.telegram.bots.domain.results.accounts import TelegramBotAccess
from src.apps.telegram.emoji.app.interfaces.sets import ITelegramEmojiGateway
from src.apps.telegram.emoji.domain.dtos.sets import EmojiAsset, EmojiSetCreate
from src.apps.telegram.emoji.domain.errors import TelegramEmojiError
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

    async def create_set(self, bot_id: int, data: EmojiSetCreate) -> str:
        """Create a static sticker set under the bot's configured owner."""
        access = await self.bots.access(bot_id)
        owner_id = self._owner(access)
        accepted = await self.gateway.create_set(access, data, owner_id)
        self._require_acceptance(accepted)
        return data.name

    async def add(self, bot_id: int, name: str, asset: EmojiAsset) -> None:
        """Add one static image to a set owned through the selected bot."""
        access = await self.bots.access(bot_id)
        accepted = await self.gateway.add(
            access, name, asset, self._owner(access)
        )
        self._require_acceptance(accepted)

    @staticmethod
    def _owner(access: TelegramBotAccess) -> int:
        owner_id = access.owner_telegram_id
        if owner_id is None:
            raise TelegramEmojiError(
                message="Set a Telegram owner before editing emoji sets",
                message_code="telegram_emoji_owner_required",
                status_code=409,
            )
        return owner_id

    @staticmethod
    def _require_acceptance(accepted: bool) -> None:
        if not accepted:
            raise TelegramEmojiError(
                message="Telegram rejected the emoji set operation",
                message_code="telegram_emoji_rejected",
                status_code=502,
            )
