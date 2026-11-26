from collections import defaultdict, deque

from papilio.infra.db.tools.decorators import transactional
from papilio_tasks.apps.outbox import OutboxWriter
from papilio_tasks.apps.outbox import decorators as outbox

from src.apps.core.downloader.download.domain.errors import DownloadRouteError
from src.apps.core.downloader.download.domain.routing import DownloadRouting
from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobRecords,
)
from src.apps.core.downloader.handler.domain.dtos.requests import (
    DownloadReady,
    DownloadRequest,
    DownloadTextRequest,
)
from src.apps.core.downloader.handler.domain.models.jobs import (
    DownloadJobModel,
)
from src.apps.core.downloader.handler.domain.results.jobs import (
    DownloadSubmission,
)
from src.apps.core.downloader.handler.domain.status import DownloadStatus
from src.apps.core.downloader.handler.infra.broker.publishers import (
    download_ready,
)
from src.apps.core.downloader.links.app.interfaces.queries import ILinkQueries
from src.apps.core.downloader.links.domain.results.targets import LinkMatch
from src.apps.core.users.profiles.app.interfaces.queries import IUserProfiles


def _ready_event(download_id: int) -> DownloadReady:
    return DownloadReady(download_id=download_id)


def _ready_events(
    submissions: tuple[DownloadSubmission, ...],
) -> list[DownloadReady]:
    return [
        DownloadReady(download_id=item.download_id)
        for item in submissions
        if item.download_id is not None
    ]


class DownloadJobAdmission:
    def __init__(
        self,
        links: ILinkQueries,
        profiles: IUserProfiles,
        records: IDownloadJobRecords,
        outbox: OutboxWriter,
    ) -> None:
        self.links = links
        self.profiles = profiles
        self.records = records
        self.outbox = outbox

    @transactional
    @outbox.publish(download_ready, select=_ready_event)
    async def submit(self, request: DownloadRequest) -> int:
        """Accept one validated link and its event in the same transaction."""
        target = self.links.resolve(request.url)
        DownloadRouting.check_admission(target.operation)
        await self.profiles.get_by_id(request.profile_id)
        saved = await self.records.create(
            self._job(request.profile_id, target.url)
        )
        return saved.id

    @transactional
    @outbox.publish_batch(download_ready, select=_ready_events)
    async def submit_text(
        self, request: DownloadTextRequest
    ) -> tuple[DownloadSubmission, ...]:
        """Accept valid links in bulk and report every link in input order."""
        matches = [
            self._check_match(match) for match in self.links.scan(request.text)
        ]
        jobs = [
            self._job(request.profile_id, match.target.url)
            for match in matches
            if match.target is not None
        ]
        ids = iter(await self._save_batch(request.profile_id, jobs))
        return tuple(
            DownloadSubmission(
                match.offset,
                next(ids) if match.target is not None else None,
                match.error,
            )
            for match in matches
        )

    @transactional
    async def enqueue_ready(self, profile_id: int, download_id: int) -> bool:
        """Register another event only for an owned, ready job."""
        if not await self.records.is_owned_ready(profile_id, download_id):
            return False
        await self.outbox.append(
            download_ready, DownloadReady(download_id=download_id)
        )
        return True

    @transactional
    async def cancel_ready(self, profile_id: int, download_id: int) -> bool:
        """Cancel an owned ready job before the worker claims it."""
        cancelled = await self.records.cancel_ready(profile_id, download_id)
        return cancelled

    async def _save_batch(
        self, profile_id: int, jobs: list[DownloadJobModel]
    ) -> tuple[int, ...]:
        if not jobs:
            return ()
        await self.profiles.get_by_id(profile_id)
        rows = await self.records.bulk_create(jobs)
        by_url: dict[str, deque[int]] = defaultdict(deque)
        # PostgreSQL does not guarantee RETURNING order.
        for row in sorted(rows, key=lambda row: row.id):
            by_url[row.source_url].append(row.id)
        return tuple(by_url[job.source_url].popleft() for job in jobs)

    @staticmethod
    def _job(profile_id: int, url: str) -> DownloadJobModel:
        return DownloadJobModel(
            profile_id=profile_id, source_url=url, status=DownloadStatus.READY
        )

    @staticmethod
    def _check_match(match: LinkMatch) -> LinkMatch:
        if match.target is not None:
            try:
                DownloadRouting.check_admission(match.target.operation)
            except DownloadRouteError as error:
                return LinkMatch(match.offset, error=str(error))
        return match
