from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import ContentType, IdType


class DownloadRequest(BaseDTO):
    profile_id: IdType
    url: ContentType


class DownloadReady(BaseDTO):
    download_id: IdType
