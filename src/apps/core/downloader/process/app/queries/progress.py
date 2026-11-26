from datetime import UTC, datetime

from papilio.errors.exceptions import NotFoundException

from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobStatus,
)
from src.apps.core.downloader.handler.domain.status import DownloadStatus
from src.apps.core.downloader.process.app.interfaces.progress import (
    IProcessSamples,
)
from src.apps.core.downloader.process.domain.results.samples import (
    TransferProgress,
)
from src.apps.core.downloader.process.domain.results.views import (
    AdminProcess,
    PublicProcess,
)
from src.apps.core.downloader.process.domain.timing import TransferTiming


class ProcessQueries:
    def __init__(
        self, jobs: IDownloadJobStatus, samples: IProcessSamples
    ) -> None:
        self.jobs = jobs
        self.samples = samples

    async def admin(self, profile_id: int, download_id: int) -> AdminProcess:
        """Read the ordered outcomes and live transfer measurements.

        Args:
            profile_id: Authoritative profile that owns the job.
            download_id: Identity to track.
        Returns:
            Full job view with fresh measurements and ETA in seconds, if known.
        Raises:
            NotFoundException: The job does not belong to the profile.
        """
        job = await self.jobs.find_owned(profile_id, download_id)
        if job is None:
            raise self._missing(download_id)
        sample = await self._live(download_id, job.status)
        return AdminProcess(
            job.id,
            job.status,
            job.items,
            job.failure,
            sample,
            self._eta(job.status, sample),
        )

    async def public(self, profile_id: int, download_id: int) -> PublicProcess:
        """Read the owner's current file position and remaining seconds.

        Args:
            profile_id: Verified profile from the trusted consumer.
            download_id: Identity to track.
        Returns:
            State, current position and ETA in seconds, if known.
        Raises:
            NotFoundException: The job does not belong to the profile.
        """
        status = await self.jobs.state_owned(profile_id, download_id)
        if status is None:
            raise self._missing(download_id)
        sample = await self._live(download_id, status)
        return PublicProcess(
            download_id,
            status,
            sample.position if sample else None,
            self._eta(status, sample),
        )

    async def _live(
        self, download_id: int, status: DownloadStatus
    ) -> TransferProgress | None:
        if status is DownloadStatus.RUNNING:
            sample = await self.samples.find(download_id)
            if sample is not None and TransferTiming.is_live(
                sample, datetime.now(UTC)
            ):
                return sample
        return None

    @staticmethod
    def _eta(
        status: DownloadStatus, sample: TransferProgress | None
    ) -> int | None:
        if sample is not None:
            return TransferTiming.complete_in(sample)
        if status in (DownloadStatus.STORED, DownloadStatus.PARTIAL):
            return 0
        return None

    @staticmethod
    def _missing(download_id: int) -> NotFoundException:
        return NotFoundException(
            message="Download job not found",
            message_code="download_job_not_found",
            entity="download_job",
            identifier="id",
            identifier_value=download_id,
        )
