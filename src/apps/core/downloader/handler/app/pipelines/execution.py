from src.apps.core.downloader.download.app.interfaces.downloads import (
    IDownload,
)
from src.apps.core.downloader.download.domain.errors import DownloadRouteError
from src.apps.core.downloader.download.domain.results.files import (
    DownloadStored,
)
from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobExecution,
)
from src.apps.core.downloader.handler.domain.results.jobs import JobItem
from src.apps.core.downloader.handler.domain.status import DownloadStatus
from src.apps.core.downloader.links.app.interfaces.queries import ILinkQueries
from src.apps.core.downloader.links.domain.enums.operations import (
    LinkOperation,
)
from src.apps.core.downloader.links.domain.errors import LinkError
from src.shared.media.errors import MediaSourceError


class DownloadJobRunner:
    def __init__(
        self,
        links: ILinkQueries,
        jobs: IDownloadJobExecution,
        download: IDownload,
    ) -> None:
        self.links = links
        self.jobs = jobs
        self.download = download

    async def run(self, download_id: int) -> None:
        """Claim and process a job without repeating storage on redelivery.

        Args:
            download_id: Identity of the committed ready job.
        Returns:
            None after recording its outcome or skipping an existing claim.
        Raises:
            Exception: An uncertain failure leaves the job running. It must
                not be restarted because files may have committed.
        """
        job = await self.jobs.claim(download_id)
        if job is None:
            return
        items: list[JobItem] = []
        stored = 0
        failure = None
        try:
            target = self.links.resolve(job.source_url)
            if target.operation is LinkOperation.REDIRECT:
                target = await self.links.follow(target)
            async for item in self.download.store(target):
                if isinstance(item, DownloadStored):
                    stored += 1
                    items.append(
                        JobItem(position=item.position, file_id=item.file_id)
                    )
                else:
                    items.append(
                        JobItem(position=item.position, reason=item.reason)
                    )
        except (DownloadRouteError, LinkError, MediaSourceError) as error:
            failure = str(error)
        if not stored:
            status = DownloadStatus.FAILED
        elif stored != len(items) or failure is not None:
            status = DownloadStatus.PARTIAL
        else:
            status = DownloadStatus.STORED
        await self.jobs.finish(download_id, status, items, failure)
