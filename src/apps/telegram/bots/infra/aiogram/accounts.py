from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.exceptions import (
    ClientDecodeError,
    TelegramAPIError,
    TelegramUnauthorizedError,
)
from aiogram.methods import GetChatMember, GetMe

from src.apps.telegram.bots.domain.errors import TelegramAccountError
from src.apps.telegram.bots.domain.results.accounts import (
    TelegramBotAccess,
    TelegramBotIdentity,
)


class TelegramAccountGateway:
    def __init__(self, session: BaseSession) -> None:
        self.session = session

    async def identify(self, access: TelegramBotAccess) -> TelegramBotIdentity:
        """Confirm the bot identity for an approved candidate token.

        Args:
            access: Credential and optional owner selected by an operator.
        Returns:
            The native Telegram identity.
        Raises:
            TelegramAccountError: The token was rejected or not confirmed.
        """
        bot = Bot(access.token.get_secret_value(), session=self.session)
        try:
            result = await bot(GetMe())
        except TelegramUnauthorizedError:
            raise TelegramAccountError(
                message="Telegram rejected the bot token",
                message_code="telegram_bot_rejected",
                status_code=422,
            ) from None
        except (TelegramAPIError, ClientDecodeError):
            raise TelegramAccountError(
                message="Telegram bot identity could not be confirmed",
                message_code="telegram_bot_unconfirmed",
                status_code=502,
            ) from None
        return TelegramBotIdentity(
            result.id, result.first_name, result.username
        )

    async def owner_premium(self, access: TelegramBotAccess) -> bool | None:
        """Observe the selected owner from their existing private bot chat.

        Args:
            access: Confirmed bot credential and configured owner.
        Returns:
            The owner's observed Premium flag, or None when unavailable.
        """
        owner = access.owner_telegram_id
        result = None
        if owner is not None:
            bot = Bot(access.token.get_secret_value(), session=self.session)
            try:
                member = await bot(GetChatMember(chat_id=owner, user_id=owner))
            except (TelegramAPIError, ClientDecodeError):
                pass
            else:
                user = member.user
                if user.id == owner and not user.is_bot:
                    result = bool(user.is_premium)
        return result
