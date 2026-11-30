from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.exceptions import (
    ClientDecodeError,
    TelegramAPIError,
    TelegramUnauthorizedError,
)
from aiogram.methods import GetChatMember, GetMe

from src.apps.telegram.connections.bots.domain.enums.registration import (
    BotRegistrationError,
)
from src.apps.telegram.connections.bots.domain.results.accounts import (
    TelegramBotAccess,
    TelegramBotIdentity,
    TelegramBotIdentityCheck,
)


class TelegramAccountGateway:
    def __init__(self, session: BaseSession) -> None:
        self.session = session

    async def identify(
        self, access: TelegramBotAccess
    ) -> TelegramBotIdentityCheck:
        """Confirm the bot identity for an approved candidate token.

        Args:
            access: Credential and optional owner selected by an operator.
        Returns:
            The verified identity or a safe explanation of the failed check.
        """
        bot = Bot(access.token.get_secret_value(), session=self.session)
        try:
            result = await bot(GetMe())
        except TelegramUnauthorizedError:
            check = TelegramBotIdentityCheck(
                None, BotRegistrationError.REJECTED
            )
        except (TelegramAPIError, ClientDecodeError):
            check = TelegramBotIdentityCheck(
                None, BotRegistrationError.UNCONFIRMED
            )
        else:
            check = TelegramBotIdentityCheck(
                None, BotRegistrationError.UNCONFIRMED
            )
            if result.is_bot:
                identity = TelegramBotIdentity(
                    result.id,
                    result.first_name,
                    result.username,
                    inline_queries=result.supports_inline_queries is True,
                )
                check = TelegramBotIdentityCheck(identity, None)
        return check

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
