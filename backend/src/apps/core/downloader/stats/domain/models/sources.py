from dataclasses import dataclass

from src.apps.core.downloader.stats.domain.models.series import (
    DownloadStatsTotals,
)
from src.shared.enums.channels import DownloadChannel


@dataclass(frozen=True, slots=True)
class DownloadSourceStats:
    channel: DownloadChannel | None
    totals: DownloadStatsTotals
