from datetime import datetime

from papilio.schemas.outputs import BaseOutput

from src.shared.enums.channels import DownloadChannel

from ...domain.dtos.series import StatsBucket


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
