from papilio.schemas.results import PagedType

from src.apps.core.downloader.handler.app.interfaces.jobs import (
    IDownloadJobRecords,
)
from src.apps.core.downloader.handler.domain.dtos.requests import (
    DownloadJobBatch,
    DownloadJobPage,
)
from src.apps.core.downloader.handler.domain.enums.status import DownloadStatus
from src.apps.core.downloader.handler.domain.models.work import (
    DownloadJobSummary,
    DownloadJobView,
)


class DownloadJobReaderService:
    def __init__(self, records: IDownloadJobRecords) -> None:
        self.records = records

    async def list_owned(
        self,
        profile_id: int,
        query: DownloadJobPage,
    ) -> PagedType[DownloadJobSummary]:
        """Read recent, optionally filtered jobs for one profile."""
        result = await self.records.page_owned(
            profile_id,
            query.status,
            limit=query.per_page,
            offset=(query.page - 1) * query.per_page,
        )
        return result

    async def find_owned(
        self,
        profile_id: int,
        download_id: int,
    ) -> DownloadJobView | None:
        """Read the owner's status without handing off an active session."""
        result = await self.records.find_owned(profile_id, download_id)
        return result

    async def state_owned(
        self, profile_id: int, download_id: int
    ) -> DownloadStatus | None:
        """Read the authoritative state without loading outcome details."""
        status = await self.records.state_owned(profile_id, download_id)
        return status

    async def find_owned_batch(
        self,
        profile_id: int,
        request: DownloadJobBatch,
    ) -> tuple[DownloadJobView, ...]:
        """Read owned jobs once, in first-requested order, omitting missing."""
        ids = tuple(dict.fromkeys(request.ids))
        if not ids:
            result = ()
        else:
            jobs = await self.records.find_owned_ids(profile_id, ids)
            by_id = {job.id: job for job in jobs}
            result = tuple(by_id[id] for id in ids if id in by_id)
        return result
