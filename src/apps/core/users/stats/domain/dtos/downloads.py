"""Observed data from one positively confirmed download delivery."""

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import IdType
from papilio.types.constants import INT64_MAX
from pydantic import AwareDatetime, Field

from src.shared.enums.channels import DownloadChannel


class ConfirmedDownload(BaseDTO):
    delivery_id: IdType
    profile_id: IdType
    channel: DownloadChannel
    size_bytes: int = Field(ge=0, le=INT64_MAX)
    count: IdType = 1
    confirmed_at: AwareDatetime
