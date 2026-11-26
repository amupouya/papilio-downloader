from dishka import AsyncContainer
from papilio.infra.db.tools.decorators import transactional
from papilio.infra.scopes import Inject, request_scoped

from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobRecords,
)
from src.apps.core.downloader.handler.domain.results.jobs import (
    ClaimedDownload,
    JobItem,
)
from src.apps.core.downloader.handler.domain.status import DownloadStatus


class DownloadJobExecution:
    def __init__(self, container: AsyncContainer) -> None:
        self.container = container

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
