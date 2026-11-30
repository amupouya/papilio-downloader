from collections.abc import Sequence
from datetime import timedelta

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
from src.apps.core.downloader.handler.domain.status import DownloadStatus
from src.apps.core.users.profiles.app.interfaces.reads import IUserProfiles
from src.apps.telegram.appearance.buttons.app.interfaces.records import (
    ITelegramButtonReaderService,
)
from src.apps.telegram.appearance.buttons.domain.enums.keys import ButtonKey
from src.apps.telegram.appearance.buttons.domain.results.appearance import (
    TelegramButtonAppearance,
)
from src.apps.telegram.appearance.content.app.interfaces.records import (
    ITelegramContentReaderService,
)
from src.apps.telegram.appearance.content.domain.locales import localized_copy
from src.apps.telegram.appearance.settings.app.interfaces.records import (
    ITelegramSettingsReaderService,
)
from src.apps.telegram.connections.bots.app.interfaces.accounts import (
    ITelegramBots,
)
from src.apps.telegram_ui.deliveries.app.interfaces.records import (
    ITelegramDeliveryRecords,
)
from src.apps.telegram_ui.deliveries.app.services.completion import (
    TelegramDeliveryCompletion,
)
from src.apps.telegram_ui.deliveries.domain.results.notices import (
    DeliveryNotices,
    FileExpiry,
    SavedFileAction,
)
from src.apps.telegram_ui.deliveries.domain.results.progress import (
    DeliveryMessage,
    PendingDelivery,
)
from src.apps.telegram_ui.deliveries.domain.results.records import (
    DeliveryFile,
    DeliveryOutcome,
    DeliveryPreparation,
    ReadyDelivery,
)
from src.apps.telegram_ui.deliveries.domain.status import DeliveryStatus
from src.shared.enums.channels import DownloadChannel


class TelegramDeliveryExecution:
    recheck = timedelta(seconds=2)
    send_timeout = timedelta(hours=1)

    def __init__(self, container: AsyncContainer) -> None:
        self.container = container

    @request_scoped
    @transactional
    async def due(
        self, limit: int, *, records: ITelegramDeliveryRecords = Inject()
    ) -> Sequence[int]:
        """Recover stale sends and read a bounded due batch."""
        await records.recover(utc_now() - self.send_timeout, limit)
        result = await records.due(limit)
        return result

    @request_scoped
    @transactional
    async def prepare(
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
                    owner = await profiles.get_by_id(row.profile_id)
                    access = await bots.access(row.bot_id)
                    presentation = await content.find_current(row.bot_id)
                    status_button = await buttons.find_appearance(
                        row.bot_id, ButtonKey.DOWNLOAD_STATUS
                    )
                    if presentation is not None:
                        status_button = TelegramButtonAppearance.effective(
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
                            owner.telegram_user_id,
                            row.message_id,
                            access,
                            localized_copy(presentation.texts, row.locale)
                            if presentation
                            else {},
                            status_button,
                        ),
                        ready_count,
                        len(row.job_ids),
                        running_job,
                    )
            else:
                owner = await profiles.get_by_id(row.profile_id)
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
                    status_button = TelegramButtonAppearance.effective(
                        presentation.buttons.get(ButtonKey.DOWNLOAD_STATUS),
                        status_button,
                    )
                texts = (
                    localized_copy(presentation.texts, row.locale)
                    if presentation is not None
                    else {}
                )
                notices = (
                    DeliveryNotices.from_content(texts, presentation.images)
                    if presentation is not None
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
                        expiry = FileExpiry.from_texts(
                            options.ph_delete_after_seconds, texts
                        )
                    if options is not None and options.delete_after_save:
                        style = await buttons.find_appearance(
                            row.bot_id, ButtonKey.FILE_SAVED
                        )
                        saved_file = SavedFileAction(
                            (
                                texts.get(
                                    "button_file_saved", ButtonKey.FILE_SAVED
                                )
                            )[:96],
                            TelegramButtonAppearance.effective(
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
                    owner.telegram_user_id,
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
                )
        return prepared

    @request_scoped
    @transactional
    async def finish(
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
