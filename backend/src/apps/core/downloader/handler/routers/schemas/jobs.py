from typing import Self

from papilio.api.responses.meta import PagerMeta
from papilio.schemas.outputs import BaseOutput
from papilio.schemas.results import PagedType
from papilio.types.aliases import IdType

from src.apps.core.downloader.handler.domain.dtos.requests import (
    DownloadJobBatch,
    DownloadJobPage,
)
from src.apps.core.downloader.handler.domain.enums.status import DownloadStatus
from src.apps.core.downloader.handler.domain.models.work import (
    DownloadJobSummary,
)
from src.shared.http.filters import ChoiceFilter


class DownloadAcceptedOutput(BaseOutput):
    id: int


class DownloadSubmissionOutput(BaseOutput):
    offset: int
    download_id: int | None
    error: str | None


class DownloadJobSummaryOutput(BaseOutput):
    id: int
    status: DownloadStatus


class DownloadJobMeta(BaseOutput):
    pager: PagerMeta
    filters: list[ChoiceFilter]

    @classmethod
    def from_page(
        cls, query: DownloadJobPage, page: PagedType[DownloadJobSummary]
    ) -> Self:
        """Build paging and the supported job status filter choices."""
        return cls(
            pager=PagerMeta.from_total(
                query.page, query.per_page, page.total_items
            ),
            filters=[ChoiceFilter.enum("status", "Status", DownloadStatus)],
        )


class DownloadItemOutput(BaseOutput):
    position: int
    file_id: int | None = None
    reason: str | None = None


class DownloadJobOutput(BaseOutput):
    id: int
    status: DownloadStatus
    items: tuple[DownloadItemOutput, ...]
    failure: str | None


class OwnedJobBatch(DownloadJobBatch):
    profile_id: IdType
