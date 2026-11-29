from asyncio import Semaphore, timeout

from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.exceptions import ClientDecodeError, TelegramAPIError
from aiogram.methods import GetChatMember

from src.apps.telegram.audience.memberships.infra.aiogram.mappers import (
    MembershipMapper,
)
from src.apps.telegram.connections.bots.domain.results.accounts import (
    TelegramBotAccess,
)


class TelegramMembershipGateway:
    def __init__(self, session: BaseSession) -> None:
        self.session = session
        self.slots = Semaphore(16)

    async def is_member(
        self, access: TelegramBotAccess, chat_id: int, telegram_user_id: int
    ) -> bool | None:
        """Read authoritative membership by stable Telegram identities."""
        bot = Bot(access.token.get_secret_value(), session=self.session)
        try:
            async with timeout(5), self.slots:
                result = await bot(
                    GetChatMember(chat_id=chat_id, user_id=telegram_user_id),
                    request_timeout=4,
                )
        except (TelegramAPIError, ClientDecodeError, TimeoutError):
            present = None
        else:
            present = MembershipMapper.present(result)
        return present
