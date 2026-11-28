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
from src.apps.core.media.formats.domain.options import OutputFormat


class DownloadRequest(BaseDTO):
    profile_id: IdType
    url: ContentType
    output_format: OutputFormat | None = None


class DownloadTextRequest(BaseDTO):
    profile_id: IdType
    text: ContentType
    output_format: OutputFormat | None = None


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
