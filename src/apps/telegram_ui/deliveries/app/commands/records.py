from papilio.infra.db.tools.decorators import transactional
from papilio.utils.dates import utc_now

from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobAdmission,
    IDownloadJobStatus,
)
from src.apps.core.downloader.handler.domain.dtos.requests import (
    DownloadJobBatch,
    DownloadTextRequest,
)
from src.apps.core.downloader.handler.domain.status import DownloadStatus
from src.apps.telegram_ui.deliveries.app.interfaces.records import (
    ITelegramDeliveryRecords,
)
from src.apps.telegram_ui.deliveries.domain.models.records import (
    TelegramDeliveryModel,
)
from src.apps.telegram_ui.deliveries.domain.results.records import (
    DeliveryAccepted,
    DeliveryCheck,
)
from src.apps.telegram_ui.deliveries.domain.status import DeliveryStatus


class TelegramRequests:
    def __init__(
        self,
        records: ITelegramDeliveryRecords,
        admission: IDownloadJobAdmission,
        jobs: IDownloadJobStatus,
    ) -> None:
        self.records = records
        self.admission = admission
        self.jobs = jobs

    @transactional
    async def submit(
        self, bot_id: int, profile_id: int, update_id: int, text: str
    ) -> DeliveryAccepted | None:
        """Accept one update and its Core queue intents in one transaction.

        Args:
            bot_id: Bot that received the update.
            profile_id: Authenticated user with a saved start observation.
            update_id: Telegram's idempotency key within the bot.
            text: Link text or the selected result URL.
        Returns:
            Admission counters, or None when Telegram replays the update.
        """
        row = TelegramDeliveryModel(
            bot_id=bot_id,
            profile_id=profile_id,
            update_id=update_id,
            job_ids=[],
            status=DeliveryStatus.WAITING,
            due_at=utc_now(),
        )
        id = await self.records.reserve(row)
        if id is None:
            return None
        submissions = await self.admission.submit_text(
            DownloadTextRequest(profile_id=profile_id, text=text)
        )
        jobs = [
            item.download_id
            for item in submissions
            if item.download_id is not None
        ]
        await self.records.attach(id, jobs)
        return DeliveryAccepted(id, len(jobs), len(submissions) - len(jobs))

    @transactional
    async def check(
        self, bot_id: int, profile_id: int, id: int
    ) -> DeliveryCheck | None:
        """Read status only for the same owner and bot."""
        request = await self.records.find_owned(bot_id, profile_id, id)
        if request is None:
            return None
        jobs = (
            await self.jobs.find_owned_batch(
                profile_id, DownloadJobBatch(ids=request.job_ids)
            )
            if request.job_ids
            else ()
        )
        ready = sum(
            job.status in (DownloadStatus.STORED, DownloadStatus.PARTIAL)
            for job in jobs
        )
        return DeliveryCheck(request.status, ready, len(request.job_ids))
