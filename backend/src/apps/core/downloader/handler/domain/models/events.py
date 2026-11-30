"""Payloads and data for this capability."""

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import (
    IdType,
)


class DownloadReady(BaseDTO):
    download_id: IdType
