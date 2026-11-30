from src.apps.core.downloader.download.app.interfaces.downloads import (
    IDownload,
)
from src.apps.core.downloader.download.domain.errors import DownloadRouteError
from src.apps.core.downloader.download.domain.models.files import DownloadItem
from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobLifecycleService,
)
from src.apps.core.downloader.handler.app.policies.completion import (
    DownloadCompletionPolicy,
)
from src.apps.core.downloader.links.app.interfaces.links import (
    ILinkInspectionService,
)
from src.apps.core.downloader.links.domain.errors import LinkError
from src.shared.enums.channels import DownloadChannel
from src.shared.media.errors import MediaSourceError


class DownloadJobRunner:
    def __init__(
        self,
        jobs: IDownloadJobLifecycleService,
        download: IDownload,
        links: ILinkInspectionService,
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
        items: list[DownloadItem] = []
        failure = None
        channel: DownloadChannel | None = None
        try:
            target = await self.links.resolve_final(job.source_url)
            channel = target.channel
            async for item in self.download.store(
                target,
                download_id=download_id,
                output_format=job.output_format,
            ):
                items.append(item)
        except (DownloadRouteError, LinkError, MediaSourceError) as error:
            failure = str(error)
        completion = DownloadCompletionPolicy.complete(
            tuple(items), channel=channel, failure=failure
        )
        await self.jobs.finish(download_id, completion)
