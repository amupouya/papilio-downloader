from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.exceptions import (
    ClientDecodeError,
    TelegramAPIError,
    TelegramBadRequest,
    TelegramForbiddenError,
    TelegramRetryAfter,
)
from papilio.errors.exceptions import NotFoundException

from src.apps.core.storage.files.app.interfaces.downloads import IFileDownload
from src.apps.telegram.appearance.content.app.interfaces.photos import (
    ITelegramPhoto,
)
from src.apps.telegram_ui.deliveries.domain.results.records import (
    ConfirmedFile,
    DeliveryOutcome,
    ReadyDelivery,
)
from src.apps.telegram_ui.deliveries.domain.status import DeliveryStatus
from src.apps.telegram_ui.deliveries.infra.aiogram.saved import (
    SavedFileKeyboard,
)
from src.settings.config import TelegramAPIConfig
from src.shared.messenger.input_files import TelegramFileInput


class TelegramFileDelivery:
    public_max_file_bytes = 50 * 1024 * 1024
    local_max_file_bytes = 2000 * 1024 * 1024
    request_timeout = 90

    def __init__(
        self,
        downloads: IFileDownload,
        session: BaseSession,
        photos: ITelegramPhoto,
        config: TelegramAPIConfig,
    ) -> None:
        self.downloads = downloads
        self.session = session
        self.photos = photos
        self.large_upload_timeout = config.large_upload_timeout

    async def send(self, delivery: ReadyDelivery) -> DeliveryOutcome:
        """Send originals in order and preserve uncertain outcomes."""
        bot = Bot(
            delivery.access.token.get_secret_value(), session=self.session
        )
        confirmed: list[ConfirmedFile] = []
        uncertain = False
        limit = (
            self.local_max_file_bytes
            if self.session.api.is_local
            else self.public_max_file_bytes
        )
        keyboard = (
            SavedFileKeyboard.build(delivery.saved_file)
            if delivery.saved_file
            else None
        )
        for item in delivery.files:
            try:
                async with self.downloads.open(item.file_id) as file:
                    size = file.metadata.size_bytes
                    if size > limit:
                        continue
                    timeout = (
                        self.large_upload_timeout
                        if size > self.public_max_file_bytes
                        else self.request_timeout
                    )
                    message = await bot.send_document(
                        chat_id=delivery.chat_id,
                        document=TelegramFileInput(
                            file.metadata.original_name, file.source
                        ),
                        request_timeout=timeout,
                        reply_markup=keyboard,
                    )
                    confirmed.append(ConfirmedFile(item, size, message.date))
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
        notice = None
        if uncertain or (not sent and delivery.unconfirmed):
            status = DeliveryStatus.UNKNOWN
        elif sent and sent == len(delivery.files) and not delivery.incomplete:
            status = DeliveryStatus.SENT
            notice = delivery.notices.complete
            cover = delivery.notices.cover
            if delivery.bot_id is not None and cover:
                await self.photos.send(
                    delivery.bot_id,
                    cover,
                    lambda photo: bot.send_photo(
                        delivery.chat_id, photo, request_timeout=5
                    ),
                )
        else:
            notice = (
                delivery.notices.partial if sent else delivery.notices.failed
            )
            status = DeliveryStatus.PARTIAL if sent else DeliveryStatus.FAILED
        if notice:
            try:
                await bot.send_message(
                    delivery.chat_id,
                    notice.replace("{count}", str(sent))[:4096],
                    request_timeout=10,
                )
            except (TelegramAPIError, ClientDecodeError):
                pass
        return DeliveryOutcome(status, tuple(confirmed))
