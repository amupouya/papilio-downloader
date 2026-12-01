from papilio.infra.db.tools.decorators import transactional
from papilio.utils.dates import utc_now

from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobRegistration,
)
from src.apps.core.downloader.handler.domain.dtos.requests import (
    DownloadTextRequest,
)
from src.apps.core.media.formats.domain.enums.format import OutputFormat
from src.apps.telegram_ui.deliveries.app.interfaces.deliveries import (
    ITelegramDeliveryRecords,
)
from src.apps.telegram_ui.deliveries.domain.enums.status import DeliveryStatus
from src.apps.telegram_ui.deliveries.domain.models.admission import (
    DeliveryRequestKey,
    SharedDeliveryTarget,
)
from src.apps.telegram_ui.deliveries.domain.models.db import (
    TelegramDeliveryModel,
)
from src.apps.telegram_ui.deliveries.domain.models.delivery import (
    DeliveryAccepted,
)
from src.shared.enums.locales import TelegramLocale


class TelegramAdmission:
    def __init__(
        self, records: ITelegramDeliveryRecords, jobs: IDownloadJobRegistration
    ) -> None:
        self.records = records
        self.jobs = jobs

    @transactional
    async def admit(
        self,
        bot_id: int,
        profile_id: int,
        key: DeliveryRequestKey,
        text: str,
        *,
        output_format: OutputFormat | None = None,
        locale: TelegramLocale = TelegramLocale.PERSIAN,
        target: SharedDeliveryTarget | None = None,
    ) -> DeliveryAccepted | None:
        """Commit an eligible update and its Core jobs atomically.

        Args:
            bot_id: Bot that received the update.
            profile_id: Authorized requester or channel installer.
            key: An update ID or a Mini App key scoped to the profile and bot.
            text: Link text or the selected result URL.
            output_format: Explicit selection, or the user's saved format.
            locale: Language used for Telegram delivery messages.
            target: Origin and reply destination for a shared chat.
        Returns:
            Admission counters, or None when Telegram replays the update.
        """
        row = TelegramDeliveryModel(
            bot_id=bot_id,
            profile_id=profile_id,
            locale=locale,
            chat_id=target.chat_id if target else None,
            thread_id=target.thread_id if target else None,
            reply_to_message_id=target.message_id if target else None,
            credit_user=target.credit_user if target else True,
            update_id=key.value if key.source == "update" else None,
            mini_app_request_id=key.value
            if key.source == "mini_app"
            else None,
            job_ids=[],
            status=DeliveryStatus.WAITING,
            due_at=utc_now(),
        )
        id = await self.records.reserve(row)
        result = None
        if id is not None:
            submissions = await self.jobs.register_text(
                DownloadTextRequest(
                    profile_id=profile_id,
                    text=text,
                    output_format=output_format,
                )
            )
            jobs = [
                item.download_id
                for item in submissions
                if item.download_id is not None
            ]
            rejected = len(submissions) - len(jobs)
            await self.records.attach(id, jobs, rejected)
            result = DeliveryAccepted(id, len(jobs), rejected, tuple(jobs))
        elif key.source == "mini_app":
            previous = await self.records.find_by_mini_app_key(
                bot_id, profile_id, key.value
            )
            if previous is not None:
                result = DeliveryAccepted(
                    previous.id, len(previous.job_ids), previous.rejected
                )
        return result
