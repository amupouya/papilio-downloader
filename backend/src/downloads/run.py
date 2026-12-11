from src.apps.core.downloader.download.app.interfaces.downloads import (
    IDownload,
)
from src.apps.core.downloader.download.domain.errors import DownloadRouteError
from src.apps.core.downloader.download.domain.models.files import DownloadItem
from src.apps.core.downloader.links.app.interfaces.links import (
    ILinkInspectionService,
)
from src.apps.core.downloader.links.domain.errors import LinkError
from src.downloads.data import DownloadJobCompletion, DownloadStatus
from src.downloads.interfaces import IDownloadJobLifecycleService
from src.shared.enums.channels import DownloadChannel
from src.shared.media.errors import MediaSourceError


class DownloadCompletionPolicy:
    @staticmethod
    def complete(
        items: tuple[DownloadItem, ...],
        *,
        channel: DownloadChannel | None,
        failure: str | None,
    ) -> DownloadJobCompletion:
        """Classify the final job and count committed files and bytes.

        Args:
            items: File outcomes in source order, excluding unobserved files.
            channel: Route resolved from the input link, if known.
            failure: Expected error that ended the download early, if any.
        Returns:
            The job completion with the original item outcomes unchanged.
        """
        stored_files = 0
        stored_bytes = 0
        for item in items:
            if item.kind == "stored":
                stored_files += 1
                stored_bytes += item.size_bytes
        status = DownloadStatus.from_outcome(
            stored=stored_files, total=len(items), failure=failure
        )
        return DownloadJobCompletion(
            status=status,
            items=items,
            channel=channel,
            failure=failure,
            stored_files=stored_files,
            stored_bytes=stored_bytes,
        )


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
