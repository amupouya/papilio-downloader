from typing import Annotated

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import IdType
from pydantic import Field, NonNegativeInt, PositiveInt

from src.apps.core.storage.files.domain.dtos.uploads import FileUpload


class UploadTransfer(BaseDTO):
    download_id: IdType
    position: PositiveInt
    inbox: Annotated[str, Field(pattern=r"^_INBOX\.[a-zA-Z0-9]{1,64}$")]
    total_bytes: NonNegativeInt | None
    data: FileUpload


class UploadReceipt(BaseDTO):
    file_id: IdType | None
