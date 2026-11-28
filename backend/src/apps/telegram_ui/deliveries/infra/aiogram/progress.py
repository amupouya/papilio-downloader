from html import escape

from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.enums import ParseMode
from aiogram.exceptions import ClientDecodeError, TelegramAPIError

from src.apps.core.downloader.process.domain.results.samples import (
    TransferProgress,
)
from src.apps.core.downloader.process.domain.timing import TransferTiming
from src.apps.telegram_ui.deliveries.domain.results.progress import (
    DeliveryMessage,
    PendingDelivery,
)
from src.apps.telegram_ui.deliveries.domain.status import DeliveryStatus
from src.apps.telegram_ui.interaction.domain.appearance import BotAppearance
from src.apps.telegram_ui.interaction.domain.copy import CopyKey


class TelegramProgressCards:
    _final = {
        DeliveryStatus.SENT: ("✅", CopyKey.STATUS_SENT),
        DeliveryStatus.PARTIAL: ("◐", CopyKey.STATUS_PARTIAL),
        DeliveryStatus.FAILED: ("⚠", CopyKey.STATUS_FAILED),
        DeliveryStatus.UNKNOWN: ("◷", CopyKey.STATUS_UNKNOWN),
    }

    def __init__(self, session: BaseSession) -> None:
        self.session = session

    async def pending(
        self, delivery: PendingDelivery, sample: TransferProgress | None
    ) -> None:
        """Refresh the owned card with the observed stage and live counters."""
        copy = BotAppearance(texts=delivery.message.texts)
        label = (
            CopyKey.STATUS_PREPARING
            if delivery.running_job is not None
            else CopyKey.STATUS_WAITING
        )
        heading = copy.text(label)
        lines = [
            copy.text(
                CopyKey.STATUS_PROGRESS,
                variables={
                    "ready": str(delivery.ready),
                    "total": str(delivery.total),
                },
            )
        ]
        if sample is not None:
            heading, transfer = self._transfer(copy, sample)
            lines.extend(transfer)
        await self._edit(delivery.message, "◷", heading, lines)

    async def sending(self, message: DeliveryMessage) -> None:
        """Show the distinct delivery stage while the file is sent."""
        copy = BotAppearance(texts=message.texts)
        await self._edit(message, "↗", copy.text(CopyKey.STATUS_SENDING), ())

    async def finished(
        self, message: DeliveryMessage, status: DeliveryStatus, count: int
    ) -> None:
        """Replace the progress card with the confirmed delivery outcome."""
        copy = BotAppearance(texts=message.texts)
        icon, key = self._final[status]
        lines = (
            (
                copy.text(
                    CopyKey.STATUS_SENT_FILES, variables={"count": str(count)}
                ),
            )
            if count
            else ()
        )
        await self._edit(message, icon, copy.text(key), lines)

    async def _edit(
        self,
        message: DeliveryMessage,
        icon: str,
        heading: str,
        lines: list[str] | tuple[str, ...],
    ) -> None:
        bot = Bot(
            message.access.token.get_secret_value(), session=self.session
        )
        details = "\n".join(escape(line[:400]) for line in lines)
        text = f"{icon} <b>{escape(heading[:180])}</b>"
        if details:
            text = f"{text}\n\n{details}"
        try:
            await bot.edit_message_text(
                chat_id=message.chat_id,
                message_id=message.message_id,
                text=text,
                parse_mode=ParseMode.HTML,
                request_timeout=3,
            )
        except (TelegramAPIError, ClientDecodeError):
            # A stale, unchanged or deleted card must not interrupt delivery.
            pass

    @classmethod
    def _transfer(
        cls, copy: BotAppearance, sample: TransferProgress
    ) -> tuple[str, list[str]]:
        phase = CopyKey.STATUS_DOWNLOADING
        transferred = sample.received_bytes
        total = sample.total_bytes
        if total and sample.received_bytes >= total:
            phase = (
                CopyKey.STATUS_UPLOADING
                if sample.uploaded_bytes < total
                else CopyKey.STATUS_TRANSFERRED
            )
            transferred = sample.uploaded_bytes
        heading = copy.text(
            phase, variables={"position": str(sample.position)}
        )
        lines = []
        if total:
            percent = min(100, transferred * 100 // total)
            filled = percent // 10
            lines.append(f"{'━' * filled}{'─' * (10 - filled)}  {percent}٪")
        lines.append(
            copy.text(
                CopyKey.STATUS_DOWNLOAD_BYTES,
                variables={"size": cls._size(sample.received_bytes, total)},
            )
        )
        if sample.uploaded_bytes or phase is CopyKey.STATUS_UPLOADING:
            lines.append(
                copy.text(
                    CopyKey.STATUS_UPLOAD_BYTES,
                    variables={
                        "size": cls._size(sample.uploaded_bytes, total)
                    },
                )
            )
        eta = TransferTiming.complete_in(sample)
        if eta is not None:
            lines.append(
                copy.text(CopyKey.STATUS_ETA, variables={"seconds": str(eta)})
            )
        return heading, lines

    @staticmethod
    def _size(value: int, total: int | None) -> str:
        size = f"{value / (1024 * 1024):.2f}"
        if total is not None:
            size = f"{size} / {total / (1024 * 1024):.2f}"
        return f"{size} MB"
