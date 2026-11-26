from papilio.schemas.inputs import BaseDTO
from papilio.schemas.outputs import BaseOutput
from papilio.types.aliases import ContentType

from src.apps.core.downloader.links.domain.enums.operations import (
    LinkOperation,
)
from src.shared.enums.channels import DownloadChannel


class LinkInspectionInput(BaseDTO):
    url: ContentType


class LinkTextInput(BaseDTO):
    text: ContentType


class LinkInspectionOutput(BaseOutput):
    channel: DownloadChannel
    operation: LinkOperation
    identity: str | None
    owner: str | None
    member_id: str | None
    short_variant: str | None


class LinkMatchOutput(BaseOutput):
    offset: int
    target: LinkInspectionOutput | None
    error: str | None
