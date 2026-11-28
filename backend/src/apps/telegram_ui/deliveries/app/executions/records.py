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
from src.apps.core.users.profiles.app.interfaces.queries import IUserProfiles
from src.apps.telegram.bots.app.interfaces.accounts import ITelegramBots
from src.apps.telegram.buttons.app.interfaces.records import ITelegramButtons
from src.apps.telegram.buttons.domain.enums.keys import ButtonKey
from src.apps.telegram.buttons.domain.results.appearance import (
    TelegramButtonAppearance,
)
from src.apps.telegram.content.app.interfaces.records import ITelegramContent
from src.apps.telegram.settings.app.interfaces.records import ITelegramSettings
from src.apps.telegram_ui.deliveries.app.commands.completion import (
    TelegramDeliveryCompletion,
)
from src.apps.telegram_ui.deliveries.app.interfaces.records import (
    ITelegramDeliveryRecords,
)
from src.apps.telegram_ui.deliveries.domain.results.notices import (
    DeliveryNotices,
    SavedFileAction,
)
from src.apps.telegram_ui.deliveries.domain.results.records import (
    DeliveryFile,
    DeliveryOutcome,
    ReadyDelivery,
)
from src.apps.telegram_ui.deliveries.domain.status import DeliveryStatus
from src.shared.enums.channels import DownloadChannel


class TelegramDeliveryExecution:
    recheck = timedelta(seconds=8)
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
        content: ITelegramContent = Inject(),
        settings: ITelegramSettings = Inject(),
        buttons: ITelegramButtons = Inject(),
    ) -> ReadyDelivery | None:
        """Claim a terminal Core outcome before attempting Bot API delivery."""
        ready = None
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
            else:
                files = tuple(
                    DeliveryFile(
                        job.id,
                        item["file_id"],
                        DownloadChannel(
                            item.get("channel", DownloadChannel.PH)
                        ),
                    )
                    for job in outcomes
                    for item in job.items
                    if "file_id" in item
                )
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
                notices = (
                    DeliveryNotices.from_content(
                        presentation.texts, presentation.images
                    )
                    if presentation is not None
                    else DeliveryNotices()
                )
                saved_file = None
                if files:
                    options = await settings.find_current(row.bot_id)
                    if options is not None and options.delete_after_save:
                        texts = presentation.texts if presentation else {}
                        style = await buttons.find_appearance(
                            row.bot_id, ButtonKey.FILE_SAVED
                        )
                        saved_file = SavedFileAction(
                            (
                                texts.get("button_file_saved")
                                or "ذخیره کردم، حذف پیام"
                            )[:96],
                            style or TelegramButtonAppearance(),
                        )
                ready = ReadyDelivery(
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
                )
        return ready

    @request_scoped
    async def finish(
        self,
        delivery: ReadyDelivery,
        outcome: DeliveryOutcome,
        *,
        completion: TelegramDeliveryCompletion = Inject(),
    ) -> None:
        """Record the observed Telegram delivery result."""
        await completion.commit(delivery, outcome)
