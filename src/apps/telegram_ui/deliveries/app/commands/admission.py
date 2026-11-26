from papilio.infra.db.tools.decorators import transactional
from papilio.utils.dates import utc_now

from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobAdmission,
)
from src.apps.core.downloader.handler.domain.dtos.requests import (
    DownloadTextRequest,
)
from src.apps.telegram_ui.deliveries.app.interfaces.records import (
    ITelegramDeliveryRecords,
)
from src.apps.telegram_ui.deliveries.domain.models.records import (
    TelegramDeliveryModel,
)
from src.apps.telegram_ui.deliveries.domain.results.records import (
    DeliveryAccepted,
)
from src.apps.telegram_ui.deliveries.domain.status import DeliveryStatus


class TelegramAdmission:
    def __init__(
        self, records: ITelegramDeliveryRecords, jobs: IDownloadJobAdmission
    ) -> None:
        self.records = records
        self.jobs = jobs

    @transactional
    async def admit(
        self, bot_id: int, profile_id: int, update_id: int, text: str
    ) -> DeliveryAccepted | None:
        """Accept an eligible update and its Core queue intents atomically.

        Args:
            bot_id: Bot that received the update.
            profile_id: Authorized user with a saved start observation.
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
        result = None
        if id is not None:
            submissions = await self.jobs.submit_text(
                DownloadTextRequest(profile_id=profile_id, text=text)
            )
            jobs = [
                item.download_id
                for item in submissions
                if item.download_id is not None
            ]
            await self.records.attach(id, jobs)
            result = DeliveryAccepted(
                id, len(jobs), len(submissions) - len(jobs)
            )
        return result
