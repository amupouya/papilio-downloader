from asyncio import gather

from anyio import CapacityLimiter
from papilio.infra.db.transaction import active_transaction

from src.apps.core.downloader.download.domain.errors import DownloadRouteError
from src.apps.core.downloader.download.domain.routing import DownloadRouting
from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobExecution,
    IDownloadJobStatus,
)
from src.apps.core.downloader.handler.domain.dtos.requests import (
    DownloadReady,
    DownloadRequest,
    DownloadTextRequest,
)
from src.apps.core.downloader.handler.domain.errors import (
    DownloadPublicationError,
)
from src.apps.core.downloader.handler.domain.results.jobs import (
    DownloadSubmission,
)
from src.apps.core.downloader.handler.domain.status import DownloadStatus
from src.apps.core.downloader.handler.infra.broker.publishers import (
    download_ready,
)
from src.apps.core.downloader.links.app.interfaces.queries import ILinkQueries
from src.apps.core.downloader.links.domain.results.targets import (
    LinkMatch,
)


class DownloadHandler:
    _MAX_IN_FLIGHT = 8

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
        """Classify, commit and publish without accessing the source network.

        Args:
            request: A link submitted by a registered profile.
        Returns:
            The numeric ID after JetStream confirms accepting its event.
        Raises:
            DownloadPublicationError: Publication is uncertain. The error
                retains the ID of the committed job for explicit republishing.
        """
        self._require_own_transaction()
        target = self.links.resolve(request.url)
        DownloadRouting.check_admission(target.operation)
        download_id = await self.jobs.register(request.profile_id, target.url)
        await self._publish(download_id)
        return download_id

    async def submit_text(
        self, request: DownloadTextRequest
    ) -> tuple[DownloadSubmission, ...]:
        """Register independent links and report outcomes in text order.

        Args:
            request: Message text and its authenticated profile. The existing
                link scanner bounds the text and the number of candidates.
        Returns:
            One result per link occurrence, ordered by text offset. A result
            with an ID and error is committed but not confirmed by NATS.
        Raises:
            LinkError: The whole text exceeds the scanner's limits.
            Exception: The owner could not be checked or the batch not saved.
        """
        self._require_own_transaction()
        matches = self.links.scan(request.text)
        if not matches:
            return ()
        resolved = [self._accept_match(match) for match in matches]
        sources = {
            match.offset: match.target.url
            for match in resolved
            if match.target is not None
        }
        by_offset = {
            match.offset: DownloadSubmission(match.offset, error=match.error)
            for match in resolved
            if match.target is None
        }
        if sources:
            ids = await self.jobs.register_batch(
                request.profile_id, tuple(sources.values())
            )
            limiter = CapacityLimiter(self._MAX_IN_FLIGHT)
            published = await gather(
                *(
                    self._publish_match(offset, id, limiter)
                    for offset, id in zip(sources, ids, strict=True)
                )
            )
            by_offset.update((item.offset, item) for item in published)
        return tuple(by_offset[match.offset] for match in matches)

    async def cancel_ready(self, profile_id: int, download_id: int) -> bool:
        """Cancel a ready job before a worker claims it.

        Args:
            profile_id: Registered owner of the request.
            download_id: Identity of the queued request.
        Returns:
            Whether the cancellation was committed.
        """
        self._require_own_transaction()
        cancelled = await self.jobs.cancel_ready(profile_id, download_id)
        return cancelled

    async def enqueue_ready(self, profile_id: int, download_id: int) -> bool:
        """Republish the owner's ready job without creating one."""
        self._require_own_transaction()
        existing = await self.status.find_owned(profile_id, download_id)
        if existing is None or existing.status is not DownloadStatus.READY:
            return False
        await self._publish(download_id)
        return True

    @staticmethod
    def _require_own_transaction() -> None:
        if active_transaction() is not None:
            raise RuntimeError("Download command requires its own transaction")

    @staticmethod
    def _accept_match(match: LinkMatch) -> LinkMatch:
        if match.target is None:
            return match
        try:
            DownloadRouting.check_admission(match.target.operation)
        except DownloadRouteError as error:
            return LinkMatch(match.offset, error=str(error))
        return match

    async def _publish_match(
        self, offset: int, download_id: int, limiter: CapacityLimiter
    ) -> DownloadSubmission:
        # FastStream NATS has no batch of independent acknowledged messages.
        try:
            async with limiter:
                await self._publish(download_id)
        except DownloadPublicationError as error:
            return DownloadSubmission(offset, download_id, str(error))
        return DownloadSubmission(offset, download_id)

    @staticmethod
    async def _publish(download_id: int) -> None:
        try:
            await download_ready.publish(
                DownloadReady(download_id=download_id)
            )
        except Exception as error:
            raise DownloadPublicationError(download_id) from error
