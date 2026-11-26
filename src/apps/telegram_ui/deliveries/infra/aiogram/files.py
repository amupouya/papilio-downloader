from collections.abc import AsyncGenerator

from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.exceptions import (
    ClientDecodeError,
    TelegramAPIError,
    TelegramBadRequest,
    TelegramForbiddenError,
    TelegramRetryAfter,
)
from aiogram.types import InputFile
from anyio.abc import ByteReceiveStream
from papilio.errors.exceptions import NotFoundException

from src.apps.core.storage.files.app.interfaces.downloads import IFileDownload
from src.apps.telegram_ui.deliveries.domain.results.records import (
    ConfirmedFile,
    DeliveryOutcome,
    ReadyDelivery,
)
from src.apps.telegram_ui.deliveries.domain.status import DeliveryStatus


class TelegramFileInput(InputFile):
    def __init__(self, filename: str, source: ByteReceiveStream) -> None:
        super().__init__(filename=filename)
        self.source = source

    async def read(self, bot: Bot) -> AsyncGenerator[bytes]:
        """Feed bounded plaintext chunks to aiogram without buffering files."""
        async for chunk in self.source:
            yield chunk


class TelegramFileDelivery:
    max_file_bytes = 50 * 1024 * 1024
    request_timeout = 90

    def __init__(self, downloads: IFileDownload, session: BaseSession) -> None:
        self.downloads = downloads
        self.session = session

    async def send(self, delivery: ReadyDelivery) -> DeliveryOutcome:
        """Send originals in order and preserve uncertain outcomes."""
        bot = Bot(
            delivery.access.token.get_secret_value(), session=self.session
        )
        confirmed: list[ConfirmedFile] = []
        uncertain = False
        for item in delivery.files:
            try:
                async with self.downloads.open(item.file_id) as file:
                    if file.metadata.size_bytes > self.max_file_bytes:
                        continue
                    message = await bot.send_document(
                        chat_id=delivery.chat_id,
                        document=TelegramFileInput(
                            file.metadata.original_name, file.source
                        ),
                        request_timeout=self.request_timeout,
                    )
                    confirmed.append(
                        ConfirmedFile(
                            item, file.metadata.size_bytes, message.date
                        )
                    )
            except (
                NotFoundException,
                TelegramBadRequest,
                TelegramForbiddenError,
                TelegramRetryAfter,
            ):
                continue
            except (TelegramAPIError, ClientDecodeError):
                uncertain = True
                break

        sent = len(confirmed)
        if uncertain or (not sent and delivery.unconfirmed):
            status = DeliveryStatus.UNKNOWN
        elif sent and sent == len(delivery.files) and not delivery.incomplete:
            status = DeliveryStatus.SENT
        else:
            text = (
                f"📦 {sent} فایل ارسال شد. دریافت بعضی فایل‌ها کامل نشد."
                if sent
                else (
                    "فایلی برای ارسال آماده نبود. "
                    "از «وضعیت درخواست» نتیجه را ببین."
                )
            )
            try:
                await bot.send_message(
                    delivery.chat_id, text, request_timeout=10
                )
            except (TelegramAPIError, ClientDecodeError):
                pass
            status = DeliveryStatus.PARTIAL if sent else DeliveryStatus.FAILED
        return DeliveryOutcome(status, tuple(confirmed))
