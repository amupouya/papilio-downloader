from asyncio import create_task, gather, sleep
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from aiogram import Bot
from aiogram.enums import ChatType
from aiogram.exceptions import ClientDecodeError, TelegramAPIError
from aiogram.types import Message


class DownloadDraft:
    delay_seconds = 0.5
    request_timeout = 1

    @classmethod
    @asynccontextmanager
    async def during(
        cls, message: Message, draft_id: int, *, enabled: bool
    ) -> AsyncGenerator[None]:
        """Show a native preview only if a private reply is still pending.

        Args:
            message: Incoming message with access to its active bot session.
            draft_id: Incoming update identity.
            enabled: Whether the final response will be a new message.
        Yields:
            Control to normal reply preparation without waiting on Telegram.
        """
        task = None
        bot = message.bot
        if (
            enabled
            and draft_id
            and bot
            and message.chat.type == ChatType.PRIVATE
        ):
            task = create_task(
                cls._show(
                    bot, message.chat.id, draft_id, message.message_thread_id
                )
            )
        try:
            yield
        finally:
            if task is not None:
                task.cancel()
                await gather(task, return_exceptions=True)

    @classmethod
    async def _show(
        cls, bot: Bot, chat_id: int, draft_id: int, thread_id: int | None
    ) -> None:
        await sleep(cls.delay_seconds)
        try:
            await bot.send_message_draft(
                chat_id=chat_id,
                draft_id=draft_id,
                message_thread_id=thread_id,
                text="",
                request_timeout=cls.request_timeout,
            )
        except (TelegramAPIError, ClientDecodeError):
            pass
