import asyncio
import logging

import httpx
from aiogram import Bot, Dispatcher
from aiohttp import web

from downloader_bot.app.delivery import DocumentDelivery
from downloader_bot.app.download_requests import DownloadRequests
from downloader_bot.app.live_search import LiveSearch
from downloader_bot.app.music_cards import MusicCards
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
from downloader_bot.infra.reminders import ReminderTransport
from downloader_bot.infra.stars import TelegramStarLedger
from downloader_bot.infra.telegram import TelegramClient
from downloader_bot.presentation import (
    COMPLETE_CAPTION,
    delivery_caption,
    error_text,
    job_screen,
)
from downloader_bot.routers.downloads import Updates
from downloader_bot.routers.inline_search import InlineSearchUpdates
from downloader_bot.routers.library import LibraryUpdates
from downloader_bot.routers.media import MediaUpdates
from downloader_bot.routers.membership import MembershipUpdates
from downloader_bot.routers.playlists import PlaylistUpdates
from downloader_bot.routers.preferences import PreferenceUpdates
from downloader_bot.routers.reminders import ReminderUpdates
from downloader_bot.routers.retired_music import RetiredMusicUpdates
from downloader_bot.routers.search import SearchUpdates
from downloader_bot.routers.sharing import SharingUpdates
from downloader_bot.routers.tips import TipUpdates


def compose(
    bot: Bot,
    backend: Backend,
    settings: BotSettings,
    bot_id: int,
    *,
    inline_enabled: bool = False,
    username: str | None = None,
) -> tuple[Dispatcher, Gateway]:
    dispatcher = Dispatcher()
    dispatcher.include_router(MembershipUpdates(backend).router)
    dispatcher.include_router(MediaUpdates(backend).router)
    dispatcher.include_router(PreferenceUpdates(backend).router)
    tips = TipRequests(backend, TelegramStarLedger(bot))
    dispatcher.include_router(TipUpdates(tips, settings.stars_enabled).router)
    telegram = TelegramClient(bot, settings.upload_seconds)
    progress = ProgressMessages(backend, telegram, job_screen)
    download_requests = DownloadRequests(backend, bot_id)
    playlist_requests = PlaylistRequests(backend, bot_id)
    music_cards = MusicCards(telegram)
    dispatcher.include_router(ReminderUpdates(backend).router)
    dispatcher.include_router(RetiredMusicUpdates().router)
    dispatcher.include_router(
        LibraryUpdates(download_requests, playlist_requests, progress).router
    )
    dispatcher.include_router(SharingUpdates(backend, progress, bot_id).router)
    dispatcher.include_router(
        PlaylistUpdates(playlist_requests, progress).router
    )
    updates = Updates(download_requests, progress, backend, backend, backend)
    dispatcher.include_router(
        SearchUpdates(
            backend, updates.offer, inline_enabled, bot_id, username
        ).router
    )
    if inline_enabled and username:
        dispatcher.include_router(
            InlineSearchUpdates(LiveSearch(backend), username).router
        )
    dispatcher.include_router(updates.router)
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
        music_cards,
        ReminderTransport(bot, settings),
    )
    return dispatcher, gateway


async def main() -> None:
    logging.basicConfig(level=logging.WARNING)
    settings = BotSettings.from_config()
    bot = create_bot(settings)
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(15, connect=5), trust_env=False
        ) as client:
            backend = Backend(client, settings)
            me = await bot.get_me()
            await BotBranding(bot).configure()
            dispatcher, gateway = compose(
                bot,
                backend,
                settings,
                me.id,
                inline_enabled=bool(me.supports_inline_queries),
                username=me.username,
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
                        "inline_query",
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
