import asyncio
import logging

import httpx
from aiogram import Dispatcher
from aiohttp import web

from downloader_bot.app.delivery import DocumentDelivery
from downloader_bot.app.download_requests import DownloadRequests
from downloader_bot.app.notices import UserNotices
from downloader_bot.app.playlists import PlaylistRequests
from downloader_bot.app.progress_messages import ProgressMessages
from downloader_bot.app.tips import TipRequests
from downloader_bot.config.settings import BotSettings
from downloader_bot.gateway import Gateway
from downloader_bot.infra.artifacts import SharedArtifactReader
from downloader_bot.infra.backend import Backend
from downloader_bot.infra.bot import create_bot
from downloader_bot.infra.branding import BotBranding
from downloader_bot.infra.stars import TelegramStarLedger
from downloader_bot.infra.telegram import TelegramClient
from downloader_bot.presentation import (
    COMPLETE_CAPTION,
    delivery_caption,
    error_text,
    job_screen,
)
from downloader_bot.routers.downloads import Updates
from downloader_bot.routers.playlists import PlaylistUpdates
from downloader_bot.routers.tips import TipUpdates


async def main() -> None:
    logging.basicConfig(level=logging.WARNING)
    settings = BotSettings.environment()
    bot = create_bot(settings)
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(15, connect=5), trust_env=False
        ) as client:
            backend = Backend(client, settings)
            me = await bot.get_me()
            await BotBranding(bot).configure()
            dispatcher = Dispatcher()
            tips = TipRequests(backend, TelegramStarLedger(bot))
            dispatcher.include_router(
                TipUpdates(tips, settings.stars_enabled).router
            )
            telegram = TelegramClient(bot, settings.upload_seconds)
            progress = ProgressMessages(backend, telegram, job_screen)
            dispatcher.include_router(
                PlaylistUpdates(
                    PlaylistRequests(backend, me.id), progress
                ).router
            )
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
                tips,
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
                    allowed_updates=[
                        "message",
                        "callback_query",
                        "pre_checkout_query",
                    ],
                    close_bot_session=False,
                )
            finally:
                gateway.ready = False
                await runner.cleanup()
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
