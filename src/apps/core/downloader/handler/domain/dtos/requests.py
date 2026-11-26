from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import (
    ContentType,
    IdType,
    ListIdType,
    PageType,
    PerPageType,
)
from pydantic import Field, PositiveInt

from src.apps.core.downloader.handler.domain.status import DownloadStatus


class DownloadRequest(BaseDTO):
    profile_id: IdType
    url: ContentType


class DownloadTextRequest(BaseDTO):
    profile_id: IdType
    text: ContentType


class DownloadJobBatch(BaseDTO):
    ids: ListIdType


class DownloadReady(BaseDTO):
    download_id: IdType


class DownloadJobPage(BaseDTO):
    profile_id: IdType
    status: DownloadStatus | None = None
    page: PageType = 1
    per_page: PerPageType = 20


class DownloadRecovery(BaseDTO):
    older_than_seconds: PositiveInt
    limit: PositiveInt = Field(le=1000)
