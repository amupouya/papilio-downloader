import asyncio
import logging

import httpx
from aiogram import Bot, Dispatcher
from aiogram.types import BotCommand
from aiohttp import web

from downloader_bot.config.settings import BotSettings
from downloader_bot.gateway import Gateway
from downloader_bot.infra.backend import Backend
from downloader_bot.infra.telegram import TelegramDelivery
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
            dispatcher.include_router(Updates(backend, me.id).router)
            gateway = Gateway(TelegramDelivery(bot, settings), bot, settings)
            runner = web.AppRunner(gateway.app, access_log=None)
            await runner.setup()
            try:
                await web.TCPSite(runner, "0.0.0.0", 8080).start()
                await bot.delete_webhook(drop_pending_updates=False)
                gateway.ready = True
                await dispatcher.start_polling(
                    bot,
                    handle_as_tasks=False,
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
