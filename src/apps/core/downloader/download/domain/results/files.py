from dataclasses import dataclass, field
from typing import Literal

from src.shared.enums.channels import DownloadChannel


@dataclass(frozen=True, slots=True)
class DownloadStored:
    position: int
    file_id: int
    size_bytes: int
    channel: DownloadChannel | None = None
    kind: Literal["stored"] = field(init=False, default="stored")


@dataclass(frozen=True, slots=True)
class DownloadFailed:
    position: int
    reason: str
    kind: Literal["failed"] = field(init=False, default="failed")


type DownloadItem = DownloadStored | DownloadFailed
