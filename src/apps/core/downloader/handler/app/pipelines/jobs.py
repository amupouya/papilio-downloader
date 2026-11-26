from src.apps.core.downloader.download.app.interfaces.downloads import (
    IDownload,
)
from src.apps.core.downloader.download.domain.errors import DownloadRouteError
from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobExecution,
)
from src.apps.core.downloader.handler.domain.results.jobs import JobItem
from src.apps.core.downloader.handler.domain.status import DownloadStatus
from src.apps.core.downloader.links.domain.errors import LinkError
from src.shared.media.errors import MediaSourceError


class DownloadJobRunner:
    def __init__(
        self,
        jobs: IDownloadJobExecution,
        download: IDownload,
    ) -> None:
        self.jobs = jobs
        self.download = download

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
        items: list[JobItem] = []
        stored = 0
        failure = None
        try:
            async for item in self.download.store(
                job.source_url, download_id=download_id
            ):
                if item.kind == "stored":
                    stored += 1
                    saved = JobItem(
                        position=item.position, file_id=item.file_id
                    )
                    if item.channel is not None:
                        saved["channel"] = item.channel.value
                    items.append(saved)
                else:
                    items.append(
                        JobItem(position=item.position, reason=item.reason)
                    )
        except (DownloadRouteError, LinkError, MediaSourceError) as error:
            failure = str(error)
        status = DownloadStatus.from_outcome(
            stored=stored, total=len(items), failure=failure
        )
        await self.jobs.finish(download_id, status, items, failure)
