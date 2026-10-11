import asyncio
import hashlib

from aiogram import Bot
from aiogram.exceptions import (
    TelegramBadRequest,
    TelegramForbiddenError,
    TelegramRetryAfter,
)
from aiogram.types import FSInputFile

from downloader_bot.config.settings import BotSettings
from downloader_contracts.api import DeliveryRequest, DeliveryResult


class TelegramDelivery:
    def __init__(self, bot: Bot, settings: BotSettings):
        self.bot, self.root = bot, settings.artifact_root
        self.slots = asyncio.Semaphore(1)

    def valid(self, request: DeliveryRequest) -> bool:
        path = self.root / f"{request.id}-{request.token}.dat"
        checksum = path.with_suffix(".sha256")
        if path.is_symlink() or checksum.is_symlink() or not path.is_file():
            return False
        if path.stat().st_size != request.bytes or request.bytes > 20_000_000:
            return False
        with path.open("rb") as source:
            digest = hashlib.file_digest(source, "sha256").hexdigest()
        return digest == checksum.read_text().strip()

    async def send(self, request: DeliveryRequest) -> DeliveryResult:
        async with self.slots:
            try:
                if not await asyncio.to_thread(self.valid, request):
                    return DeliveryResult(outcome="rejected")
                path = self.root / f"{request.id}-{request.token}.dat"
                message = await self.bot.send_document(
                    request.owner_id,
                    FSInputFile(path, filename=request.filename),
                    caption="🦋 فایل کامل دریافت‌شده از لینک شما",
                    request_timeout=110,
                )
                return DeliveryResult(
                    outcome="sent", message_id=message.message_id
                )
            except (
                TelegramBadRequest,
                TelegramForbiddenError,
                TelegramRetryAfter,
                FileNotFoundError,
            ):
                return DeliveryResult(outcome="rejected")
            except Exception:
                return DeliveryResult(outcome="unknown")
