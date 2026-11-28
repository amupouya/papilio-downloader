from dataclasses import dataclass
from datetime import datetime

from src.shared.enums.channels import DownloadChannel


@dataclass(frozen=True, slots=True)
class DownloadStatsPoint:
    bucket_at: datetime
    channel: DownloadChannel | None
    stored_jobs: int
    partial_jobs: int
    failed_jobs: int
    stored_files: int
    stored_bytes: int


@dataclass(frozen=True, slots=True)
class DownloadStatsTotals:
    jobs: int
    stored_jobs: int
    partial_jobs: int
    failed_jobs: int
    stored_files: int
    stored_bytes: int


@dataclass(frozen=True, slots=True)
class DownloadStatsReport:
    points: tuple[DownloadStatsPoint, ...]
    totals: DownloadStatsTotals
