from collections import defaultdict, deque

from papilio.infra.db.tools.decorators import transactional

from src.apps.core.downloader.download.domain.errors import DownloadRouteError
from src.apps.core.downloader.download.domain.routing import DownloadRouting
from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobRecords,
)
from src.apps.core.downloader.handler.app.validators.links import (
    DownloadLinkValidator,
)
from src.apps.core.downloader.handler.domain.dtos.requests import (
    DownloadRequest,
    DownloadTextRequest,
)
from src.apps.core.downloader.handler.domain.enums.status import DownloadStatus
from src.apps.core.downloader.handler.domain.models.db import DownloadJobModel
from src.apps.core.downloader.handler.domain.models.work import (
    DownloadSubmission,
)
from src.apps.core.downloader.links.app.interfaces.links import (
    ILinkInspectionService,
)
from src.apps.core.downloader.links.domain.formats import FormatChoices
from src.apps.core.media.formats.domain.enums.format import OutputFormat
from src.apps.core.users.profiles.app.interfaces.reads import IUserProfiles
from src.apps.core.users.settings.app.helper.formats import SettingsFormat
from src.apps.core.users.settings.app.interfaces.settings import (
    IUserSettingsReaderService,
)


class DownloadJobRegistration:
    def __init__(
        self,
        links: ILinkInspectionService,
        profiles: IUserProfiles,
        records: IDownloadJobRecords,
        preferences: IUserSettingsReaderService,
    ) -> None:
        self.links = links
        self.profiles = profiles
        self.records = records
        self.preferences = preferences

    @transactional
    async def register(self, request: DownloadRequest) -> int:
        """Register one validated job without performing broker I/O.

        Args:
            request: Profile, source link and optional format.
        Returns:
            The job ID in the transaction that owns registration.
        """
        target = self.links.resolve(request.url)
        DownloadRouting.check_admission(target.operation)
        if (
            request.output_format is not None
            and request.output_format not in FormatChoices.for_target(target)
        ):
            raise DownloadRouteError("download_format_unavailable")
        await self.profiles.get_by_id(request.profile_id)
        preferred = request.output_format
        if preferred is None:
            settings = await self.preferences.read(request.profile_id)
            preferred = SettingsFormat.resolve(settings)
        saved = await self.records.create(
            self._ready(
                request.profile_id,
                target.url,
                FormatChoices.default(target, preferred),
            )
        )
        return saved.id

    @transactional
    async def register_text(
        self, request: DownloadTextRequest
    ) -> tuple[DownloadSubmission, ...]:
        """Register valid links in bulk without performing broker I/O.

        Args:
            request: Profile, link text and optional format.
        Returns:
            One registration result per input link, in input order.
        """
        matches = [
            DownloadLinkValidator.check_download_match(
                match, request.output_format
            )
            for match in self.links.scan(request.text)
        ]
        preferred = request.output_format or OutputFormat.ORIGINAL
        if request.output_format is None and any(
            match.target is not None for match in matches
        ):
            settings = await self.preferences.read(request.profile_id)
            preferred = SettingsFormat.resolve(settings)
        jobs = [
            self._ready(
                request.profile_id,
                match.target.url,
                FormatChoices.default(match.target, preferred),
            )
            for match in matches
            if match.target is not None
        ]
        ids_by_url: dict[str, deque[int]] = defaultdict(deque)
        if jobs:
            await self.profiles.get_by_id(request.profile_id)
            rows = await self.records.bulk_create(jobs)
            # Bulk inserts do not guarantee returned row order.
            for row in sorted(rows, key=lambda row: row.id):
                ids_by_url[row.source_url].append(row.id)
        return tuple(
            DownloadSubmission(
                offset=match.offset,
                download_id=ids_by_url[match.target.url].popleft()
                if match.target is not None
                else None,
                error=match.error,
            )
            for match in matches
        )

    @staticmethod
    def _ready(
        profile_id: int, url: str, output_format: OutputFormat
    ) -> DownloadJobModel:
        """Build a new download job awaiting its first claim."""
        return DownloadJobModel(
            profile_id=profile_id,
            source_url=url,
            output_format=output_format,
            status=DownloadStatus.READY,
        )
