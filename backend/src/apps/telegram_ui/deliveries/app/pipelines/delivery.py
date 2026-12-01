from collections.abc import Sequence
from datetime import timedelta

from anyio import create_task_group
from dishka import AsyncContainer
from papilio.infra.db.tools.decorators import transactional
from papilio.infra.scopes import Inject, request_scoped
from papilio.utils.dates import utc_now

from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobStatus,
)
from src.apps.core.downloader.handler.domain.dtos.requests import (
    DownloadJobBatch,
)
from src.apps.core.downloader.handler.domain.enums.status import DownloadStatus
from src.apps.core.downloader.process.app.interfaces.progress import (
    ILiveProgress,
)
from src.apps.core.users.profiles.app.interfaces.reads import IUserProfiles
from src.apps.telegram.appearance.buttons.app.helper.appearance import (
    ButtonPresentation,
)
from src.apps.telegram.appearance.buttons.app.interfaces.buttons import (
    ITelegramButtonReaderService,
)
from src.apps.telegram.appearance.buttons.domain.enums.keys import ButtonKey
from src.apps.telegram.appearance.content.app.interfaces.content import (
    ITelegramContentReaderService,
)
from src.apps.telegram.appearance.content.domain.locales import localized_copy
from src.apps.telegram.appearance.settings.app.interfaces.settings import (
    ITelegramSettingsReaderService,
)
from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramBots,
)
from src.apps.telegram_ui.deliveries.app.interfaces.deliveries import (
    ITelegramDeliveryRecords,
    ITelegramFileDelivery,
)
from src.apps.telegram_ui.deliveries.app.interfaces.progress import (
    ITelegramProgressCards,
)
from src.apps.telegram_ui.deliveries.app.services.completion import (
    TelegramDeliveryCompletion,
)
from src.apps.telegram_ui.deliveries.domain.enums.status import DeliveryStatus
from src.apps.telegram_ui.deliveries.domain.models.delivery import (
    DeliveryFile,
    DeliveryOutcome,
    DeliveryPreparation,
    ReadyDelivery,
)
from src.apps.telegram_ui.deliveries.domain.models.notices import (
    DeliveryNotices,
    FileExpiry,
    SavedFileAction,
)
from src.apps.telegram_ui.deliveries.domain.models.progress import (
    DeliveryMessage,
    PendingDelivery,
)
from src.shared.enums.channels import DownloadChannel


class TelegramDeliveryWorker:
    def __init__(
        self,
        container: AsyncContainer,
        gateway: ITelegramFileDelivery,
        progress: ILiveProgress,
        cards: ITelegramProgressCards,
    ) -> None:
        self.container = container
        self.gateway = gateway
        self.progress = progress
        self.cards = cards

    async def run(self, limit: int) -> int:
        """Deliver a bounded batch using independent native request scopes."""
        ids = await self._due(limit)
        async with create_task_group() as group:
            for id in ids:
                group.start_soon(self._deliver, id)
        return len(ids)

    async def _deliver(self, id: int) -> None:
        prepared = await self._prepare(id)
        if prepared is not None and prepared.kind == "pending":
            sample = (
                await self.progress.find(
                    prepared.running_job, DownloadStatus.RUNNING
                )
                if prepared.running_job is not None
                else None
            )
            await self.cards.pending(prepared, sample)
        elif prepared is not None:
            await self._send(prepared)

    async def _send(self, ready: ReadyDelivery) -> None:
        result = DeliveryOutcome(DeliveryStatus.UNKNOWN)
        try:
            async with create_task_group() as group:
                if ready.message_id is not None and ready.files:
                    group.start_soon(
                        self.cards.sending,
                        DeliveryMessage(
                            ready.id,
                            ready.chat_id,
                            ready.message_id,
                            ready.access,
                            ready.texts,
                            ready.status_button,
                            show_status_button=ready.reply_to_message_id
                            is None,
                        ),
                    )
                result = await self.gateway.send(ready)
        finally:
            message_id = await self._finish(ready, result)
            if message_id is not None:
                await self.cards.finished(
                    DeliveryMessage(
                        ready.id,
                        ready.chat_id,
                        message_id,
                        ready.access,
                        ready.texts,
                        ready.status_button,
                        show_status_button=ready.reply_to_message_id is None,
                    ),
                    result.status,
                    len(result.confirmed),
                )

    recheck = timedelta(seconds=2)

    send_timeout = timedelta(hours=1)

    @request_scoped
    @transactional
    async def _due(
        self, limit: int, *, records: ITelegramDeliveryRecords = Inject()
    ) -> Sequence[int]:
        """Recover stale sends and read a bounded due batch."""
        await records.recover(utc_now() - self.send_timeout, limit)
        result = await records.due(limit)
        return result

    @request_scoped
    @transactional
    async def _prepare(
        self,
        id: int,
        *,
        records: ITelegramDeliveryRecords = Inject(),
        jobs: IDownloadJobStatus = Inject(),
        profiles: IUserProfiles = Inject(),
        bots: ITelegramBots = Inject(),
        content: ITelegramContentReaderService = Inject(),
        settings: ITelegramSettingsReaderService = Inject(),
        buttons: ITelegramButtonReaderService = Inject(),
    ) -> DeliveryPreparation | None:
        """Read live work or claim a completed batch in one transaction."""
        prepared = None
        row = await records.take(id)
        if row is not None:
            outcomes = await jobs.find_owned_batch(
                row.profile_id, DownloadJobBatch(ids=row.job_ids)
            )
            if any(
                job.status in (DownloadStatus.READY, DownloadStatus.RUNNING)
                for job in outcomes
            ):
                await records.postpone(id, utc_now() + self.recheck)
                if row.message_id is not None:
                    chat_id = row.chat_id
                    if chat_id is None:
                        owner = await profiles.get_by_id(row.profile_id)
                        chat_id = owner.telegram_user_id
                    access = await bots.access(row.bot_id)
                    presentation = await content.find_current(row.bot_id)
                    status_button = await buttons.find_appearance(
                        row.bot_id, ButtonKey.DOWNLOAD_STATUS
                    )
                    if presentation is not None:
                        status_button = ButtonPresentation.effective(
                            presentation.buttons.get(
                                ButtonKey.DOWNLOAD_STATUS
                            ),
                            status_button,
                        )
                    ready_count = 0
                    running_job = None
                    for job in outcomes:
                        if job.status in (
                            DownloadStatus.STORED,
                            DownloadStatus.PARTIAL,
                        ):
                            ready_count += 1
                        elif (
                            running_job is None
                            and job.status is DownloadStatus.RUNNING
                        ):
                            running_job = job.id
                    prepared = PendingDelivery(
                        DeliveryMessage(
                            id,
                            chat_id,
                            row.message_id,
                            access,
                            localized_copy(presentation.texts, row.locale)
                            if presentation
                            else {},
                            status_button,
                            show_status_button=row.chat_id is None,
                        ),
                        ready_count,
                        len(row.job_ids),
                        running_job,
                    )
            else:
                chat_id = row.chat_id
                if chat_id is None:
                    owner = await profiles.get_by_id(row.profile_id)
                    chat_id = owner.telegram_user_id
                access = await bots.access(row.bot_id)
                await records.finish(id, DeliveryStatus.SENDING)
                incomplete = len(outcomes) != len(row.job_ids) or any(
                    job.status is not DownloadStatus.STORED for job in outcomes
                )
                unconfirmed = len(outcomes) != len(row.job_ids) or any(
                    job.status is DownloadStatus.UNKNOWN for job in outcomes
                )
                presentation = await content.find_current(row.bot_id)
                status_button = (
                    await buttons.find_appearance(
                        row.bot_id, ButtonKey.DOWNLOAD_STATUS
                    )
                    if row.message_id is not None
                    else None
                )
                if row.message_id is not None and presentation is not None:
                    status_button = ButtonPresentation.effective(
                        presentation.buttons.get(ButtonKey.DOWNLOAD_STATUS),
                        status_button,
                    )
                texts = (
                    localized_copy(presentation.texts, row.locale)
                    if presentation is not None
                    else {}
                )
                notices = (
                    DeliveryNotices(
                        complete=texts.get("transfer_complete"),
                        partial=texts.get("transfer_partial"),
                        failed=texts.get("transfer_failed"),
                        cover=presentation.images.get("complete"),
                    )
                    if presentation is not None and row.chat_id is None
                    else DeliveryNotices()
                )
                saved_file = None
                expiry = None
                if any(
                    "file_id" in item for job in outcomes for item in job.items
                ):
                    options = await settings.find_current(row.bot_id)
                    if (
                        options is not None
                        and options.ph_delete_after_seconds is not None
                    ):
                        seconds = options.ph_delete_after_seconds
                        notice = texts.get("ph_expiry_notice", "")
                        expiry = FileExpiry(
                            seconds, notice.replace("{seconds}", str(seconds))
                        )
                    if (
                        options is not None
                        and options.delete_after_save
                        and row.chat_id is None
                    ):
                        style = await buttons.find_appearance(
                            row.bot_id, ButtonKey.FILE_SAVED
                        )
                        saved_file = SavedFileAction(
                            (
                                texts.get(
                                    "button_file_saved", ButtonKey.FILE_SAVED
                                )
                            )[:96],
                            ButtonPresentation.effective(
                                presentation.buttons.get(ButtonKey.FILE_SAVED)
                                if presentation is not None
                                else None,
                                style,
                            ),
                        )
                files = tuple(
                    DeliveryFile(
                        job.id,
                        item["file_id"],
                        DownloadChannel(
                            item.get("channel", DownloadChannel.PH)
                        ),
                        expiry=expiry
                        if item.get("channel") == DownloadChannel.PH
                        else None,
                    )
                    for job in outcomes
                    for item in job.items
                    if "file_id" in item
                )
                prepared = ReadyDelivery(
                    id,
                    row.profile_id,
                    chat_id,
                    access,
                    files,
                    incomplete,
                    unconfirmed,
                    notices=notices,
                    bot_id=row.bot_id,
                    saved_file=saved_file,
                    message_id=row.message_id,
                    texts=texts,
                    status_button=status_button,
                    thread_id=row.thread_id,
                    reply_to_message_id=row.reply_to_message_id,
                    credit_user=row.credit_user,
                )
        return prepared

    @request_scoped
    @transactional
    async def _finish(
        self,
        delivery: ReadyDelivery,
        outcome: DeliveryOutcome,
        *,
        completion: TelegramDeliveryCompletion = Inject(),
        records: ITelegramDeliveryRecords = Inject(),
    ) -> int | None:
        """Commit the result and return the tracking card identity."""
        await completion.commit(delivery, outcome)
        message_id = delivery.message_id
        if message_id is None and delivery.bot_id is not None:
            row = await records.find_owned(
                delivery.bot_id, delivery.profile_id, delivery.id
            )
            if row is not None:
                message_id = row.message_id
        return message_id
