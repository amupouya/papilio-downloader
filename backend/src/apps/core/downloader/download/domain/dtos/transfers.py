from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import IdType


class UploadReceipt(BaseDTO):
    file_id: IdType | None
