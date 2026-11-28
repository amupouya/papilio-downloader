from dataclasses import dataclass

from src.shared.enums.channels import DownloadChannel

from .series import DownloadStatsTotals


@dataclass(frozen=True, slots=True)
class DownloadSourceStats:
    channel: DownloadChannel | None
    totals: DownloadStatsTotals
