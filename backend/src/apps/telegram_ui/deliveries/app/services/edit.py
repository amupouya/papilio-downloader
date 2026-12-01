from papilio.infra.db.tools.decorators import transactional

from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobAdmission,
    IDownloadJobStatus,
)
from src.apps.core.downloader.handler.domain.dtos.requests import (
    DownloadJobBatch,
)
from src.apps.core.downloader.handler.domain.enums.status import DownloadStatus
from src.apps.core.media.formats.domain.enums.format import OutputFormat
from src.apps.core.users.profiles.domain.models.db import UserProfileModel
from src.apps.core.users.settings.app.interfaces.settings import (
    IUserSettingsReaderService,
)
from src.apps.telegram.audience.memberships.app.helper.access import (
    PromotionAccess,
)
from src.apps.telegram.audience.memberships.app.interfaces.memberships import (
    ITelegramMemberships,
)
from src.apps.telegram_ui.deliveries.app.interfaces.deliveries import (
    ITelegramDeliveryRecords,
)
from src.apps.telegram_ui.deliveries.app.services.admission import (
    TelegramAdmission,
)
from src.apps.telegram_ui.deliveries.domain.enums.status import DeliveryStatus
from src.apps.telegram_ui.deliveries.domain.models.admission import (
    DeliveryRequestKey,
    SharedDeliveryTarget,
)
from src.apps.telegram_ui.deliveries.domain.models.delivery import (
    DeliveryCheck,
    DeliverySubmission,
)
from src.shared.enums.locales import TelegramLocale


class TelegramRequests:
    def __init__(
        self,
        records: ITelegramDeliveryRecords,
        admission: TelegramAdmission,
        downloads: IDownloadJobAdmission,
        jobs: IDownloadJobStatus,
        memberships: ITelegramMemberships,
        settings: IUserSettingsReaderService,
    ) -> None:
        self.records = records
        self.admission = admission
        self.downloads = downloads
        self.jobs = jobs
        self.memberships = memberships
        self.settings = settings

    async def submit(
        self,
        bot_id: int,
        profile: UserProfileModel,
        key: DeliveryRequestKey,
        text: str,
        *,
        output_format: OutputFormat | None = None,
        locale: TelegramLocale | None = None,
        target: SharedDeliveryTarget | None = None,
    ) -> DeliverySubmission:
        """Check eligibility before creating a delivery and Core jobs."""
        access = await self.memberships.check(bot_id, profile.telegram_user_id)
        if PromotionAccess.allowed(access):
            if locale is None:
                saved = await self.settings.read(profile.id)
                locale = saved.language or TelegramLocale.PERSIAN
            accepted = await self.admission.admit(
                bot_id,
                profile.id,
                key,
                text,
                output_format=output_format,
                locale=locale,
                target=target,
            )
            if accepted is not None and accepted.new_jobs:
                await self.downloads.dispatch(accepted.new_jobs)
            result = DeliverySubmission(admission=accepted)
        else:
            result = DeliverySubmission(membership=access)
        return result

    @transactional
    async def check(
        self, bot_id: int, profile_id: int, id: int
    ) -> DeliveryCheck | None:
        """Read status only for the same owner and bot."""
        request = await self.records.find_owned(bot_id, profile_id, id)
        result = None
        if request is not None:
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
            result = DeliveryCheck(
                request.status,
                ready,
                len(request.job_ids),
                tuple(request.job_ids),
            )
        return result

    @transactional
    async def remember_message(
        self, bot_id: int, profile_id: int, id: int, message_id: int
    ) -> DeliveryStatus | None:
        """Bind the first tracking card and return the delivery status."""
        result = await self.records.remember_message(
            bot_id, profile_id, id, message_id
        )
        return result

    @transactional
    async def owns_job(
        self, bot_id: int, profile_id: int, id: int, job_id: int
    ) -> bool:
        """Verify that a Core job belongs to this user's bot delivery."""
        request = await self.records.find_owned(bot_id, profile_id, id)
        return request is not None and job_id in request.job_ids
