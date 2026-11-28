from collections import defaultdict, deque

from papilio.infra.db.tools.decorators import transactional
from papilio_tasks.apps.outbox import OutboxWriter
from papilio_tasks.apps.outbox import decorators as outbox

from src.apps.core.downloader.download.domain.errors import DownloadRouteError
from src.apps.core.downloader.download.domain.routing import DownloadRouting
from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobRecords,
)
from src.apps.core.downloader.handler.app.validators.links import (
    check_download_match,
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
from src.apps.core.downloader.handler.infra.broker.publishers import (
    download_ready,
)
from src.apps.core.downloader.links.app.interfaces.queries import ILinkQueries
from src.apps.core.downloader.links.domain.formats import FormatChoices
from src.apps.core.media.formats.app.interfaces.preferences import (
    IFormatPreferences,
)
from src.apps.core.media.formats.domain.options import OutputFormat
from src.apps.core.users.profiles.app.interfaces.queries import IUserProfiles


def _ready_event(download_id: int) -> DownloadReady:
    return DownloadReady.model_construct(download_id=download_id)


def _ready_events(
    submissions: tuple[DownloadSubmission, ...],
) -> list[DownloadReady]:
    return [
        DownloadReady.model_construct(download_id=item.download_id)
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
        preferences: IFormatPreferences,
    ) -> None:
        self.links = links
        self.profiles = profiles
        self.records = records
        self.outbox = outbox
        self.preferences = preferences

    @transactional
    @outbox.publish(download_ready, select=_ready_event)
    async def submit(self, request: DownloadRequest) -> int:
        """Accept one validated link and its event in the same transaction."""
        target = self.links.resolve(request.url)
        DownloadRouting.check_admission(target.operation)
        if (
            request.output_format is not None
            and request.output_format not in FormatChoices.for_target(target)
        ):
            raise DownloadRouteError("download_format_unavailable")
        await self.profiles.get_by_id(request.profile_id)
        preferred = request.output_format or await self.preferences.read(
            request.profile_id
        )
        saved = await self.records.create(
            DownloadJobModel.ready(
                request.profile_id,
                target.url,
                FormatChoices.default(target, preferred),
            )
        )
        return saved.id

    @transactional
    @outbox.publish_batch(download_ready, select=_ready_events)
    async def submit_text(
        self, request: DownloadTextRequest
    ) -> tuple[DownloadSubmission, ...]:
        """Accept valid links in bulk and report every link in input order."""
        matches = [
            check_download_match(match, request.output_format)
            for match in self.links.scan(request.text)
        ]
        preferred = request.output_format or OutputFormat.ORIGINAL
        if request.output_format is None and any(
            match.target is not None for match in matches
        ):
            preferred = await self.preferences.read(request.profile_id)
        jobs = [
            DownloadJobModel.ready(
                request.profile_id,
                match.target.url,
                FormatChoices.default(match.target, preferred),
            )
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
            result = False
        else:
            await self.outbox.append(download_ready, _ready_event(download_id))
            result = True
        return result

    @transactional
    async def cancel_ready(self, profile_id: int, download_id: int) -> bool:
        """Cancel an owned ready job before the worker claims it."""
        cancelled = await self.records.cancel_ready(profile_id, download_id)
        return cancelled

    async def _save_batch(
        self, profile_id: int, jobs: list[DownloadJobModel]
    ) -> tuple[int, ...]:
        if not jobs:
            result = ()
        else:
            await self.profiles.get_by_id(profile_id)
            rows = await self.records.bulk_create(jobs)
            by_url: dict[str, deque[int]] = defaultdict(deque)
            # PostgreSQL does not guarantee RETURNING order.
            for row in sorted(rows, key=lambda row: row.id):
                by_url[row.source_url].append(row.id)
            result = tuple(by_url[job.source_url].popleft() for job in jobs)
        return result
