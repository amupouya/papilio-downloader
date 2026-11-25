from papilio.infra.db.transaction import active_transaction

from src.apps.core.downloader.download.domain.routing import DownloadRouting
from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobExecution,
    IDownloadJobStatus,
)
from src.apps.core.downloader.handler.domain.dtos.requests import (
    DownloadReady,
    DownloadRequest,
)
from src.apps.core.downloader.handler.domain.errors import (
    DownloadPublicationError,
)
from src.apps.core.downloader.handler.domain.status import DownloadStatus
from src.apps.core.downloader.handler.infra.broker.publishers import (
    download_ready,
)
from src.apps.core.downloader.links.app.interfaces.queries import ILinkQueries
from src.apps.core.downloader.links.domain.enums.operations import (
    LinkOperation,
)


class DownloadHandler:
    def __init__(
        self,
        links: ILinkQueries,
        jobs: IDownloadJobExecution,
        status: IDownloadJobStatus,
    ) -> None:
        self.links = links
        self.jobs = jobs
        self.status = status

    async def submit(self, request: DownloadRequest) -> int:
        """Resolve, commit and publish one independent download.

        Args:
            request: A link submitted by a registered profile.
        Returns:
            The numeric ID after JetStream confirms accepting its event.
        Raises:
            DownloadPublicationError: Publication is uncertain. The error
                retains the ID of the committed job for explicit republishing.
        """
        if active_transaction() is not None:
            raise RuntimeError(
                "Download admission requires its own transaction"
            )
        target = self.links.resolve(request.url)
        if target.operation is LinkOperation.REDIRECT:
            target = await self.links.follow(target)
        DownloadRouting.check_operation(target.operation)
        download_id = await self.jobs.register(request.profile_id, target.url)
        await self._publish(download_id)
        return download_id

    async def enqueue_ready(self, profile_id: int, download_id: int) -> bool:
        """Republish the owner's ready job without creating one."""
        if active_transaction() is not None:
            raise RuntimeError(
                "Download admission requires its own transaction"
            )
        existing = await self.status.find_owned(profile_id, download_id)
        if existing is None or existing.status is not DownloadStatus.READY:
            return False
        await self._publish(download_id)
        return True

    @staticmethod
    async def _publish(download_id: int) -> None:
        try:
            await download_ready.publish(
                DownloadReady(download_id=download_id)
            )
        except Exception as error:
            raise DownloadPublicationError(download_id) from error
