from datetime import datetime

from papilio.schemas.outputs import BaseOutput

from src.apps.core.downloader.stats.domain.enums.bucket import StatsBucket
from src.shared.enums.channels import DownloadChannel


class DownloadStatsPointOutput(BaseOutput):
    bucket_at: datetime
    channel: DownloadChannel | None
    stored_jobs: int
    partial_jobs: int
    failed_jobs: int
    stored_files: int
    stored_bytes: int


class DownloadStatsTotalsOutput(BaseOutput):
    jobs: int
    stored_jobs: int
    partial_jobs: int
    failed_jobs: int
    stored_files: int
    stored_bytes: int


class DownloadStatsMeta(BaseOutput):
    from_at: datetime
    to_at: datetime
    bucket: StatsBucket
    channel: DownloadChannel | None
    totals: DownloadStatsTotalsOutput
