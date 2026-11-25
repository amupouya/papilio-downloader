from dataclasses import dataclass, field

from src.apps.core.downloader.links.domain.enums.operations import (
    LinkOperation,
)
from src.shared.enums.channels import DownloadChannel


@dataclass(frozen=True, slots=True)
class LinkTarget:
    channel: DownloadChannel
    operation: LinkOperation
    url: str = field(repr=False)
    identity: str | None = None
    owner: str | None = None
    member_id: str | None = None
    short_variant: str | None = None


@dataclass(frozen=True, slots=True)
class LinkMatch:
    offset: int
    target: LinkTarget | None = None
    error: str | None = None
