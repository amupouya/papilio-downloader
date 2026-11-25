from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import ContentType, IdType, ListIdType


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
