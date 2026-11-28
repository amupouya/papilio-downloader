from src.apps.core.downloader.download.app.interfaces.downloads import (
    IDownload,
)
from src.apps.core.downloader.download.domain.errors import DownloadRouteError
from src.apps.core.downloader.handler.app.helpers.outcomes import (
    DownloadOutcome,
)
from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobExecution,
)
from src.apps.core.downloader.handler.domain.status import DownloadStatus
from src.apps.core.downloader.links.app.interfaces.queries import ILinkQueries
from src.apps.core.downloader.links.domain.errors import LinkError
from src.apps.core.downloader.stats.domain.results.records import (
    DownloadMeasurements,
)
from src.shared.enums.channels import DownloadChannel
from src.shared.media.errors import MediaSourceError


class DownloadJobRunner:
    def __init__(
        self,
        jobs: IDownloadJobExecution,
        download: IDownload,
        links: ILinkQueries,
    ) -> None:
        self.jobs = jobs
        self.download = download
        self.links = links

    async def run(self, download_id: int) -> None:
        """Claim and process a job without repeating storage on redelivery.

        Args:
            download_id: Identity of the committed ready job.
        Returns:
            None after recording its outcome or skipping an existing claim.
        Raises:
            Exception: An uncertain failure leaves the claim for scheduled
                recovery, which can record an unknown outcome.
        """
        job = await self.jobs.claim(download_id)
        if job is None:
            return
        outcome = DownloadOutcome()
        failure = None
        channel: DownloadChannel | None = None
        try:
            target = await self.links.resolve_final(job.source_url)
            channel = target.channel
            async for item in self.download.store(
                target, download_id=download_id
            ):
                outcome.add(item, target.channel)
        except (DownloadRouteError, LinkError, MediaSourceError) as error:
            failure = str(error)
        status = DownloadStatus.from_outcome(
            stored=outcome.stored_files,
            total=len(outcome.items),
            failure=failure,
        )
        await self.jobs.finish(
            download_id,
            status,
            outcome.items,
            failure,
            measurements=DownloadMeasurements(
                channel, outcome.stored_files, outcome.stored_bytes
            ),
        )
