from aiogram import Bot
from aiogram.exceptions import (
    ClientDecodeError,
    TelegramAPIError,
    TelegramNetworkError,
    TelegramServerError,
)
from aiogram.methods.base import TelegramMethod

from src.shared.messenger.changes import TelegramChangeStatus


class TelegramMutation:
    @staticmethod
    async def apply(
        bot: Bot, method: TelegramMethod[bool]
    ) -> TelegramChangeStatus:
        """Classify a Bot API mutation without repeating an uncertain call.

        Args:
            bot: Credential-bound client borrowing the shared session.
            method: Exact native mutation returning a Boolean receipt.
        Returns:
            Applied, rejected or unconfirmed based on Telegram's response.
        """
        try:
            accepted = await bot(method, request_timeout=10)
        except (ClientDecodeError, TelegramNetworkError, TelegramServerError):
            result = TelegramChangeStatus.UNCONFIRMED
        except TelegramAPIError:
            result = TelegramChangeStatus.REJECTED
        else:
            result = (
                TelegramChangeStatus.APPLIED
                if accepted
                else TelegramChangeStatus.REJECTED
            )
        return result
