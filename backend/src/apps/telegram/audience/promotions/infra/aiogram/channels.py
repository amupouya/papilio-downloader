from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.enums import ChatMemberStatus, ChatType
from aiogram.exceptions import (
    ClientDecodeError,
    TelegramAPIError,
    TelegramBadRequest,
    TelegramForbiddenError,
)
from aiogram.methods import GetChat, GetChatMember
from aiogram.methods.base import TelegramMethod

from src.apps.telegram.audience.promotions.domain.errors import (
    PromotionChannelError,
)
from src.apps.telegram.audience.promotions.domain.results.channels import (
    PromotionChannel,
)
from src.apps.telegram.connections.bots.domain.results.accounts import (
    TelegramBotAccess,
)


class TelegramPromotionChannels:
    def __init__(self, session: BaseSession) -> None:
        self.session = session

    async def resolve(
        self, access: TelegramBotAccess, username: str
    ) -> PromotionChannel:
        """Resolve a public channel by username through Telegram."""
        bot = Bot(access.token.get_secret_value(), session=self.session)
        chat = await self._request(
            bot, GetChat(chat_id=f"@{username.removeprefix('@').lower()}")
        )
        if (
            chat.type != ChatType.CHANNEL
            or not chat.username
            or not chat.title
        ):
            raise PromotionChannelError(
                message="Use the username of a public Telegram channel",
                message_code="promotion_channel_required",
                status_code=422,
            )
        return PromotionChannel(chat.id, chat.username.lower(), chat.title)

    async def require_admin(
        self, access: TelegramBotAccess, chat_id: int
    ) -> None:
        """Require the access Telegram guarantees for membership checks."""
        bot = Bot(access.token.get_secret_value(), session=self.session)
        member = await self._request(
            bot, GetChatMember(chat_id=chat_id, user_id=bot.id)
        )
        if member.status not in (
            ChatMemberStatus.ADMINISTRATOR,
            ChatMemberStatus.CREATOR,
        ):
            raise PromotionChannelError(
                message="Make this bot an administrator of the channel",
                message_code="promotion_bot_admin_required",
                status_code=409,
            )

    @staticmethod
    async def _request[T](bot: Bot, method: TelegramMethod[T]) -> T:
        try:
            result = await bot(method, request_timeout=5)
        except (TelegramBadRequest, TelegramForbiddenError):
            raise PromotionChannelError(
                message="This bot cannot read the selected Telegram channel",
                message_code="promotion_channel_unreadable",
                status_code=422,
            ) from None
        except (TelegramAPIError, ClientDecodeError):
            raise PromotionChannelError(
                message="Telegram could not verify the promotion channel",
                message_code="promotion_channel_unavailable",
                status_code=502,
            ) from None
        return result
