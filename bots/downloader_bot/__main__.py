import asyncio
import logging

import httpx
from aiogram import Bot, Dispatcher
from aiogram.types import BotCommand
from aiohttp import web

from downloader_bot.app.delivery import DocumentDelivery
from downloader_bot.app.download_requests import DownloadRequests
from downloader_bot.app.notices import UserNotices
from downloader_bot.app.progress_messages import ProgressMessages
from downloader_bot.config.settings import BotSettings
from downloader_bot.gateway import Gateway
from downloader_bot.infra.artifacts import SharedArtifactReader
from downloader_bot.infra.backend import Backend
from downloader_bot.infra.telegram import TelegramClient
from downloader_bot.presentation import (
    COMPLETE_CAPTION,
    delivery_caption,
    error_text,
    job_screen,
)
from downloader_bot.routers.downloads import Updates


async def main() -> None:
    logging.basicConfig(level=logging.WARNING)
    settings = BotSettings.environment()
    bot = Bot(settings.token.get_secret_value())
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(15, connect=5), trust_env=False
        ) as client:
            backend = Backend(client, settings)
            me = await bot.get_me()
            await bot.set_my_name("Papilio Downloader")
            await bot.set_my_commands(
                [
                    BotCommand(
                        command="start", description="🦋 خانه و راهنما"
                    ),
                    BotCommand(command="jobs", description="📦 دانلودهای من"),
                    BotCommand(command="usage", description="📊 مصرف من"),
                ]
            )
            dispatcher = Dispatcher()
            telegram = TelegramClient(bot)
            progress = ProgressMessages(backend, telegram, job_screen)
            dispatcher.include_router(
                Updates(DownloadRequests(backend, me.id), progress).router
            )
            gateway = Gateway(
                DocumentDelivery(
                    SharedArtifactReader(settings),
                    telegram,
                    COMPLETE_CAPTION,
                    delivery_caption,
                ),
                UserNotices(telegram, error_text),
                settings,
                progress,
            )
            runner = web.AppRunner(gateway.app, access_log=None)
            await runner.setup()
            try:
                await web.TCPSite(runner, "0.0.0.0", 8080).start()
                await bot.delete_webhook(drop_pending_updates=False)
                gateway.ready = True
                await dispatcher.start_polling(
                    bot,
                    handle_as_tasks=True,
                    tasks_concurrency_limit=16,
                    allowed_updates=["message", "callback_query"],
                    close_bot_session=False,
                )
            finally:
                gateway.ready = False
                await runner.cleanup()
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
