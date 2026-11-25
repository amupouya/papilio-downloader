from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class DownloadStored:
    position: int
    file_id: int
    size_bytes: int


@dataclass(frozen=True, slots=True)
class DownloadFailed:
    position: int
    reason: str


type DownloadItem = DownloadStored | DownloadFailed
