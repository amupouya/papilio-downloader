from src.apps.core.downloader.download.domain.errors import DownloadRouteError
from src.apps.core.downloader.download.domain.routing import DownloadRouting
from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobAdmission,
)
from src.apps.core.downloader.handler.domain.dtos.requests import (
    DownloadRequest,
    DownloadTextRequest,
)
from src.apps.core.downloader.handler.domain.results.jobs import (
    DownloadSubmission,
)
from src.apps.core.downloader.links.app.interfaces.queries import ILinkQueries
from src.apps.core.downloader.links.domain.results.targets import (
    LinkMatch,
)


class DownloadHandler:
    def __init__(
        self,
        links: ILinkQueries,
        jobs: IDownloadJobAdmission,
    ) -> None:
        self.links = links
        self.jobs = jobs

    async def submit(self, request: DownloadRequest) -> int:
        """Classify locally and durably accept one download.

        Args:
            request: A link submitted by a registered profile.
        Returns:
            The numeric ID committed with its pending publication.
        """
        target = self.links.resolve(request.url)
        DownloadRouting.check_admission(target.operation)
        download_id = await self.jobs.register(request.profile_id, target.url)
        return download_id

    async def submit_text(
        self, request: DownloadTextRequest
    ) -> tuple[DownloadSubmission, ...]:
        """Register independent links and report outcomes in text order.

        Args:
            request: Message text and its authenticated profile. The existing
                link scanner bounds the text and the number of candidates.
        Returns:
            One result per link occurrence, ordered by text offset.
        Raises:
            LinkError: The whole text exceeds the scanner's limits.
            Exception: The owner could not be checked or the batch not saved.
        """
        matches = self.links.scan(request.text)
        checked = [self._accept_match(match) for match in matches]
        sources = tuple(
            match.target.url for match in checked if match.target is not None
        )
        ids = iter(
            await self.jobs.register_batch(request.profile_id, sources)
            if sources
            else ()
        )
        return tuple(
            DownloadSubmission(
                match.offset,
                next(ids) if match.target is not None else None,
                match.error,
            )
            for match in checked
        )

    async def cancel_ready(self, profile_id: int, download_id: int) -> bool:
        """Cancel a ready job before a worker claims it.

        Args:
            profile_id: Registered owner of the request.
            download_id: Identity of the queued request.
        Returns:
            Whether the cancellation was committed.
        """
        cancelled = await self.jobs.cancel_ready(profile_id, download_id)
        return cancelled

    async def enqueue_ready(self, profile_id: int, download_id: int) -> bool:
        """Request forwarding without creating a second job."""
        queued = await self.jobs.enqueue_ready(profile_id, download_id)
        return queued

    @staticmethod
    def _accept_match(match: LinkMatch) -> LinkMatch:
        if match.target is None:
            return match
        try:
            DownloadRouting.check_admission(match.target.operation)
        except DownloadRouteError as error:
            return LinkMatch(match.offset, error=str(error))
        return match
