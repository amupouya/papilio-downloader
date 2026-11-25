from dishka import AsyncContainer
from papilio.infra.db.tools.decorators import transactional
from papilio.infra.scopes import Inject, request_scoped

from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobRecords,
)
from src.apps.core.downloader.handler.domain.models.jobs import (
    DownloadJobModel,
)
from src.apps.core.downloader.handler.domain.results.jobs import (
    ClaimedDownload,
    DownloadJobView,
    JobItem,
)
from src.apps.core.downloader.handler.domain.status import DownloadStatus
from src.apps.core.users.profiles.app.interfaces.queries import IUserProfiles


class DownloadJobExecution:
    def __init__(self, container: AsyncContainer) -> None:
        self.container = container

    @request_scoped
    @transactional
    async def register(
        self,
        profile_id: int,
        source_url: str,
        *,
        profiles: IUserProfiles = Inject(),
        records: IDownloadJobRecords = Inject(),
    ) -> int:
        """Register a ready download for a profile that started the bot."""
        await profiles.get_by_id(profile_id)
        saved = await records.create(
            DownloadJobModel(
                profile_id=profile_id,
                source_url=source_url,
                status=DownloadStatus.READY,
            )
        )
        return saved.id

    @request_scoped
    @transactional
    async def claim(
        self, download_id: int, *, records: IDownloadJobRecords = Inject()
    ) -> ClaimedDownload | None:
        """Claim once and release the database scope before source I/O."""
        source = await records.claim(download_id)
        return ClaimedDownload(source) if source is not None else None

    @request_scoped
    @transactional
    async def finish(
        self,
        download_id: int,
        status: DownloadStatus,
        items: list[JobItem],
        failure: str | None,
        *,
        records: IDownloadJobRecords = Inject(),
    ) -> None:
        """Commit the visible final status and outcomes together."""
        if not await records.finish(download_id, status, items, failure):
            raise RuntimeError("Download is no longer claimed")

    @request_scoped
    async def find_owned(
        self,
        profile_id: int,
        download_id: int,
        *,
        records: IDownloadJobRecords = Inject(),
    ) -> DownloadJobView | None:
        """Read the owner's status without handing off an active session."""
        result = await records.find_owned(profile_id, download_id)
        return result
