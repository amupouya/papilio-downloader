"""Telegram transport composition with an optional private Bot API endpoint."""

from aiogram import Bot
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.telegram import TelegramAPIServer

from downloader_bot.config.settings import BotSettings


def create_bot(settings: BotSettings) -> Bot:
    if settings.telegram_api_url is None:
        return Bot(settings.token.get_secret_value())
    # Keep multipart uploads: no shared absolute paths with Bot API are needed.
    session = AiohttpSession(
        api=TelegramAPIServer.from_base(settings.telegram_api_url),
        timeout=settings.upload_seconds,
    )
    return Bot(settings.token.get_secret_value(), session=session)
