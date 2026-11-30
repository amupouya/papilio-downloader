from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobStatus,
)
from src.apps.core.downloader.handler.domain.errors import job_not_found
from src.apps.core.downloader.process.app.interfaces.progress import (
    ILiveProgress,
)
from src.apps.core.downloader.process.domain.results.views import (
    AdminProcess,
    PublicProcess,
)
from src.apps.core.downloader.process.domain.timing import TransferTiming


class ProgressReaderService:
    def __init__(
        self, jobs: IDownloadJobStatus, progress: ILiveProgress
    ) -> None:
        self.jobs = jobs
        self.progress = progress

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
            raise job_not_found(download_id)
        sample = await self.progress.find(download_id, job.status)
        return AdminProcess(
            job.id,
            job.status,
            job.items,
            job.failure,
            sample,
            TransferTiming.eta(job.status, sample),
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
            raise job_not_found(download_id)
        sample = await self.progress.find(download_id, status)
        return PublicProcess(
            download_id,
            status,
            sample.position if sample else None,
            TransferTiming.eta(status, sample),
        )
