from collections import OrderedDict
from datetime import UTC, datetime, timedelta
from html import escape
from weakref import WeakValueDictionary

from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.enums import ParseMode
from aiogram.exceptions import (
    ClientDecodeError,
    TelegramAPIError,
    TelegramBadRequest,
)
from aiogram.types import InlineKeyboardMarkup
from anyio import Lock

from src.apps.core.downloader.process.domain.models.samples import (
    TransferProgress,
)
from src.apps.core.downloader.process.domain.timing import TransferTiming
from src.apps.telegram.appearance.buttons.domain.enums.keys import ButtonKey
from src.apps.telegram_ui.deliveries.domain.enums.status import DeliveryStatus
from src.apps.telegram_ui.deliveries.domain.models.progress import (
    DeliveryMessage,
    PendingDelivery,
)
from src.apps.telegram_ui.interaction.app.helper.copy import BotCopy
from src.apps.telegram_ui.interaction.domain.enums.copy import CopyKey
from src.apps.telegram_ui.interaction.domain.models.appearance import (
    BotAppearance,
)
from src.apps.telegram_ui.interaction.tg.presentation import DeliveryCard


class TelegramProgressCards:
    _max_frames = 512
    _edit_timeout = 2
    _final = {
        DeliveryStatus.SENT: CopyKey.STATUS_SENT,
        DeliveryStatus.PARTIAL: CopyKey.STATUS_PARTIAL,
        DeliveryStatus.FAILED: CopyKey.STATUS_FAILED,
        DeliveryStatus.UNKNOWN: CopyKey.STATUS_UNKNOWN,
    }

    def __init__(self, session: BaseSession) -> None:
        self.session = session
        self.frames: OrderedDict[
            tuple[int, int, int],
            tuple[DeliveryStatus, str, InlineKeyboardMarkup | None],
        ] = OrderedDict()
        self.edits: WeakValueDictionary[tuple[int, int, int], Lock] = (
            WeakValueDictionary()
        )
        self.relative_time = True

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
        heading = BotCopy.text(copy, label)
        lines = [
            BotCopy.text(
                copy,
                CopyKey.STATUS_PROGRESS,
                variables={
                    "ready": str(delivery.ready),
                    "total": str(delivery.total),
                },
            )
        ]
        eta = None
        if sample is not None and sample.converting_until is not None:
            heading = BotCopy.text(
                copy,
                CopyKey.STATUS_CONVERTING,
                variables={"position": str(sample.position)},
            )
        elif sample is not None:
            heading, transfer = self._transfer(copy, sample)
            lines.extend(transfer)
            seconds = TransferTiming.complete_in(sample)
            if seconds is not None:
                deadline = sample.observed_at + timedelta(seconds=seconds)
                if deadline > datetime.now(UTC):
                    label = BotCopy.text(
                        copy,
                        CopyKey.STATUS_ETA,
                        variables={"seconds": str(seconds)},
                    )
                    eta = (label, int(deadline.timestamp()))
        await self._edit(
            delivery.message,
            DeliveryStatus.WAITING,
            heading,
            lines,
            eta=eta,
        )

    async def sending(self, message: DeliveryMessage) -> None:
        """Show the distinct delivery stage while the file is sent."""
        copy = BotAppearance(texts=message.texts)
        await self._edit(
            message,
            DeliveryStatus.SENDING,
            BotCopy.text(copy, CopyKey.STATUS_SENDING),
            (),
        )

    async def finished(
        self, message: DeliveryMessage, status: DeliveryStatus, count: int
    ) -> None:
        """Replace the progress card with the confirmed delivery outcome."""
        copy = BotAppearance(texts=message.texts)
        key = self._final[status]
        lines = (
            (
                BotCopy.text(
                    copy,
                    CopyKey.STATUS_SENT_FILES,
                    variables={"count": str(count)},
                ),
            )
            if count
            else ()
        )
        await self._edit(message, status, BotCopy.text(copy, key), lines)

    async def _edit(
        self,
        message: DeliveryMessage,
        status: DeliveryStatus,
        heading: str,
        lines: list[str] | tuple[str, ...],
        *,
        eta: tuple[str, int] | None = None,
    ) -> None:
        bot = Bot(
            message.access.token.get_secret_value(), session=self.session
        )
        details = "\n".join(escape(line[:400]) for line in lines)
        text = f"<b>{escape(heading[:180])}</b>"
        if details:
            text = f"{text}\n\n{details}"
        keyboard = (
            DeliveryCard.key(
                message.delivery_id,
                BotAppearance(
                    buttons={ButtonKey.DOWNLOAD_STATUS: message.status_button}
                    if message.status_button is not None
                    else {},
                    texts=message.texts,
                ),
            )
            if message.show_status_button
            else None
        )
        key = (bot.id, message.chat_id, message.message_id)
        lock = self.edits.get(key)
        if lock is None:
            lock = Lock()
            self.edits[key] = lock
        async with lock:
            current = self.frames.get(key)
            if (
                current is not None
                and status is DeliveryStatus.WAITING
                and current[0] is not DeliveryStatus.WAITING
            ):
                return
            await self._apply(bot, message, status, keyboard, text, eta)

    async def _apply(
        self,
        bot: Bot,
        message: DeliveryMessage,
        status: DeliveryStatus,
        keyboard: InlineKeyboardMarkup | None,
        text: str,
        eta: tuple[str, int] | None,
    ) -> None:
        frames = (text,)
        if eta is not None:
            label, deadline = eta
            label = escape(label[:400])
            plain = f"{text}\n{label}"
            frames = (plain,)
            if self.relative_time:
                native = (
                    f'{text}\n<tg-time unix="{deadline}" '
                    f'format="r">{label}</tg-time>'
                )
                frames = (native, plain)
        key = (bot.id, message.chat_id, message.message_id)
        for frame in frames:
            candidate = (status, frame, keyboard)
            if self.frames.get(key) == candidate:
                break
            try:
                await bot.edit_message_text(
                    chat_id=message.chat_id,
                    message_id=message.message_id,
                    text=frame,
                    parse_mode=ParseMode.HTML,
                    reply_markup=keyboard,
                    request_timeout=self._edit_timeout,
                )
            except TelegramBadRequest as error:
                if frame != frames[-1] and "tg-time" in error.message:
                    self.relative_time = False
                    continue
                if "message is not modified" not in error.message:
                    break
            except (TelegramAPIError, ClientDecodeError):
                break
            self.frames[key] = candidate
            self.frames.move_to_end(key)
            if len(self.frames) > self._max_frames:
                self.frames.popitem(last=False)
            break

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
        heading = BotCopy.text(
            copy, phase, variables={"position": str(sample.position)}
        )
        lines = []
        if total:
            percent = min(100, transferred * 100 // total)
            filled = percent // 10
            lines.append(f"{'━' * filled}{'─' * (10 - filled)}  {percent}٪")
        lines.append(
            BotCopy.text(
                copy,
                CopyKey.STATUS_DOWNLOAD_BYTES,
                variables={"size": cls._size(sample.received_bytes, total)},
            )
        )
        if sample.uploaded_bytes or phase is CopyKey.STATUS_UPLOADING:
            lines.append(
                BotCopy.text(
                    copy,
                    CopyKey.STATUS_UPLOAD_BYTES,
                    variables={
                        "size": cls._size(sample.uploaded_bytes, total)
                    },
                )
            )
        return heading, lines

    @staticmethod
    def _size(value: int, total: int | None) -> str:
        size = f"{value / (1024 * 1024):.2f}"
        if total is not None:
            size = f"{size} / {total / (1024 * 1024):.2f}"
        return f"{size} MB"
